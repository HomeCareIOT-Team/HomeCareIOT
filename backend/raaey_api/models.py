"""The database tables.

Everything belongs to a home. Tables that point at each other inside a home
include home_id in the link, so the database itself refuses to connect one
family's records to another's.

Kinds and statuses are text with a CHECK rule, so adding a new one later only
needs a small migration.
"""

from datetime import datetime
from enum import StrEnum
from typing import ClassVar
from uuid import UUID, uuid4

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Fixed names, so later migrations can refer to every rule.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map: ClassVar = {datetime: DateTime(timezone=True)}


class DeviceKind(StrEnum):
    CAMERA = "camera"  # the Raspberry Pi with its camera
    PARENT_PHONE = "parent_phone"


class Gender(StrEnum):
    """For the right words in Arabic and English, nothing else."""

    FEMALE = "female"
    MALE = "male"


class RoutineType(StrEnum):
    MED = "med"
    MEAL = "meal"
    ACTIVITY = "activity"
    SLEEP = "sleep"
    CUSTOM = "custom"


class ReminderStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    SNOOZED = "snoozed"
    TAKEN = "taken"
    MISSED = "missed"


class AlertKind(StrEnum):
    FALL = "fall"  # always a possible fall, never a confirmed one
    HELP = "help"


class AlertStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class Resolution(StrEnum):
    HANDLED = "handled"
    FALSE_ALARM = "false_alarm"
    PARENT_FINE = "parent_fine"


class DeliveryStatus(StrEnum):
    SENT = "sent"
    FAILED = "failed"


class EventKind(StrEnum):
    """What the timeline can show. Matches LogKind in the app."""

    CALL = "call"
    REMINDER_SENT = "reminder_sent"
    REMIND_LATER = "remind_later"
    MED_TAKEN = "med_taken"
    ASKED_HELP = "asked_help"
    SAID_FINE = "said_fine"
    FAMILY_NOTIFIED = "family_notified"
    FALSE_ALARM = "false_alarm"
    ROUTINE_UPDATED = "routine_updated"


def _choice(enum: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda members: [member.value for member in members],
    )


class Row:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class User(Row, Base):
    """A caregiver. Mom has no account: her phone is a linked device."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint(r"phone ~ '^\+[1-9][0-9]{7,14}$'", name="phone_format"),)

    firebase_uid: Mapped[str] = mapped_column(String(128), unique=True)
    phone: Mapped[str] = mapped_column(String(16), unique=True)
    name: Mapped[str | None] = mapped_column(String(80))


class Home(Row, Base):
    """The person being cared for, and everything that belongs to them."""

    __tablename__ = "homes"
    __table_args__ = (
        CheckConstraint(r"parent_phone ~ '^\+[1-9][0-9]{7,14}$'", name="parent_phone_format"),
    )

    # Empty until the caregiver has filled them in.
    parent_name: Mapped[str | None] = mapped_column(String(80))
    parent_gender: Mapped[Gender | None] = mapped_column(_choice(Gender, "parent_gender"))
    parent_phone: Mapped[str | None] = mapped_column(String(16))
    timezone: Mapped[str] = mapped_column(String(64), server_default="Africa/Cairo")


class HomeMember(Base):
    """Who may see a home, and the order in which they get alerts."""

    __tablename__ = "home_members"
    __table_args__ = (
        # Checked at the end of a change, so two people can swap places.
        UniqueConstraint("home_id", "alert_order", deferrable=True, initially="DEFERRED"),
        CheckConstraint("alert_order >= 1", name="alert_order_positive"),
    )

    home_id: Mapped[UUID] = mapped_column(
        ForeignKey("homes.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    alert_order: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Session(Row, Base):
    """A signed-in caregiver phone. Only a hash of its token is stored."""

    __tablename__ = "sessions"
    __table_args__ = (CheckConstraint("expires_at > created_at", name="expires_later"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    # A stolen token shows up as somebody using the one before the current one.
    previous_token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    rotated_at: Mapped[datetime | None]
    push_token: Mapped[str | None] = mapped_column(String(512), unique=True)
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]


class Device(Row, Base):
    """A Raspberry Pi camera, or Mom's phone. Each has its own secret key."""

    __tablename__ = "devices"
    __table_args__ = (
        UniqueConstraint("home_id", "id"),
        Index(
            "uq_devices_one_parent_phone",
            "home_id",
            unique=True,
            postgresql_where=text("kind = 'parent_phone' AND revoked_at IS NULL"),
        ),
    )

    home_id: Mapped[UUID] = mapped_column(ForeignKey("homes.id", ondelete="CASCADE"))
    kind: Mapped[DeviceKind] = mapped_column(_choice(DeviceKind, "kind"))
    name: Mapped[str] = mapped_column(String(80))
    room: Mapped[str | None] = mapped_column(String(80))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    push_token: Mapped[str | None] = mapped_column(String(512), unique=True)
    # Privacy mode: a paused camera must stop watching, not just hide.
    paused: Mapped[bool] = mapped_column(server_default=text("false"))
    last_seen_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]


class LinkCode(Row, Base):
    """A one-time code that links Mom's phone or a camera to a home.

    Codes are short, so a plain hash could be guessed. code_hash must be made
    with a secret key that is not in the database.
    """

    __tablename__ = "link_codes"
    __table_args__ = (
        CheckConstraint("expires_at > created_at", name="expires_later"),
        Index(
            "uq_link_codes_unused",
            "code_hash",
            unique=True,
            postgresql_where=text("used_at IS NULL"),
        ),
    )

    home_id: Mapped[UUID] = mapped_column(ForeignKey("homes.id", ondelete="CASCADE"), index=True)
    kind: Mapped[DeviceKind] = mapped_column(_choice(DeviceKind, "kind"))
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class RoutineItem(Row, Base):
    __tablename__ = "routine_items"
    __table_args__ = (
        UniqueConstraint("home_id", "id"),
        CheckConstraint("minute_of_day BETWEEN 0 AND 1439", name="minute_of_day_range"),
        CheckConstraint(
            "cardinality(days) BETWEEN 1 AND 7 AND days <@ ARRAY[0,1,2,3,4,5,6]::smallint[]",
            name="days_valid",
        ),
        CheckConstraint("(type = 'custom') = (custom_type IS NOT NULL)", name="custom_type_named"),
    )

    home_id: Mapped[UUID] = mapped_column(ForeignKey("homes.id", ondelete="CASCADE"))
    type: Mapped[RoutineType] = mapped_column(_choice(RoutineType, "type"))
    custom_type: Mapped[str | None] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(120))
    # Local time in the home, as minutes after midnight.
    minute_of_day: Mapped[int] = mapped_column(SmallInteger)
    # 0 is Saturday, as in the app.
    days: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))
    remind: Mapped[bool] = mapped_column(server_default=text("true"))
    # When its time or days last changed. Nobody is asked about a time that had
    # already passed by then.
    scheduled_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    # Removed items stay, so past reminders still make sense.
    deleted_at: Mapped[datetime | None]


class Reminder(Row, Base):
    __tablename__ = "reminders"
    __table_args__ = (
        ForeignKeyConstraint(
            ["home_id", "routine_item_id"],
            ["routine_items.home_id", "routine_items.id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("routine_item_id", "due_at"),
        CheckConstraint("(status = 'taken') = (taken_at IS NOT NULL)", name="taken_has_time"),
        Index("ix_reminders_home_id_due_at", "home_id", "due_at"),
        Index(
            "ix_reminders_waiting",
            "next_attempt_at",
            postgresql_where=text("status IN ('pending', 'sent', 'snoozed')"),
        ),
    )

    home_id: Mapped[UUID]
    routine_item_id: Mapped[UUID]
    # The name at that time, in case the item is renamed later.
    item_name: Mapped[str] = mapped_column(String(120))
    due_at: Mapped[datetime]
    next_attempt_at: Mapped[datetime]
    status: Mapped[ReminderStatus] = mapped_column(
        _choice(ReminderStatus, "status"), server_default="pending"
    )
    taken_at: Mapped[datetime | None]


class Alert(Row, Base):
    __tablename__ = "alerts"
    __table_args__ = (
        UniqueConstraint("home_id", "id"),
        ForeignKeyConstraint(["home_id", "device_id"], ["devices.home_id", "devices.id"]),
        # The same event sent twice, after a lost connection, counts once.
        UniqueConstraint("device_id", "source_event_id"),
        CheckConstraint("score BETWEEN 0 AND 1", name="score_range"),
        CheckConstraint(
            "(status = 'resolved') = (resolved_at IS NOT NULL)"
            " AND (status = 'resolved') = (resolution IS NOT NULL)",
            name="resolved_complete",
        ),
        CheckConstraint(
            "status <> 'acknowledged' OR acknowledged_at IS NOT NULL", name="acknowledged_has_time"
        ),
        Index("ix_alerts_home_id_occurred_at", "home_id", "occurred_at"),
        Index("ix_alerts_open", "created_at", postgresql_where=text("status = 'open'")),
    )

    home_id: Mapped[UUID] = mapped_column(ForeignKey("homes.id", ondelete="CASCADE"))
    device_id: Mapped[UUID]
    # Made by the device, once per event.
    source_event_id: Mapped[UUID]
    kind: Mapped[AlertKind] = mapped_column(_choice(AlertKind, "kind"))
    status: Mapped[AlertStatus] = mapped_column(
        _choice(AlertStatus, "status"), server_default="open"
    )
    # When it happened, by the device clock. created_at is when we heard.
    occurred_at: Mapped[datetime]
    room: Mapped[str | None] = mapped_column(String(80))
    score: Mapped[float | None]
    model_version: Mapped[str | None] = mapped_column(String(64))
    acknowledged_at: Mapped[datetime | None]
    acknowledged_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    resolved_at: Mapped[datetime | None]
    resolved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    resolution: Mapped[Resolution | None] = mapped_column(_choice(Resolution, "resolution"))


class AlertDelivery(Row, Base):
    """Each try at telling a caregiver, so we can prove it and escalate."""

    __tablename__ = "alert_deliveries"
    __table_args__ = (
        UniqueConstraint("alert_id", "user_id", "attempt"),
        CheckConstraint("attempt >= 1", name="attempt_positive"),
    )

    alert_id: Mapped[UUID] = mapped_column(ForeignKey("alerts.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    attempt: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[DeliveryStatus] = mapped_column(_choice(DeliveryStatus, "status"))
    error_code: Mapped[str | None] = mapped_column(String(64))


class Event(Row, Base):
    """One line on the timeline that both apps show."""

    __tablename__ = "events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["home_id", "alert_id"], ["alerts.home_id", "alerts.id"], ondelete="CASCADE"
        ),
        CheckConstraint(
            "actor_user_id IS NULL OR actor_device_id IS NULL", name="one_actor_at_most"
        ),
        ForeignKeyConstraint(["home_id", "actor_device_id"], ["devices.home_id", "devices.id"]),
        Index("ix_events_home_id_created_at", "home_id", "created_at"),
    )

    home_id: Mapped[UUID] = mapped_column(ForeignKey("homes.id", ondelete="CASCADE"))
    kind: Mapped[EventKind] = mapped_column(_choice(EventKind, "kind"))
    actor_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    actor_device_id: Mapped[UUID | None]
    alert_id: Mapped[UUID | None]
    # Extra text for the line, such as the medicine name or who was called.
    detail: Mapped[str | None] = mapped_column(String(120))


class RateLimit(Base):
    """How often something was tried in a period. Holds no names or addresses."""

    __tablename__ = "rate_limits"

    key_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_ends_at: Mapped[datetime] = mapped_column(primary_key=True, index=True)
    count: Mapped[int] = mapped_column(server_default=text("1"))
