"""Checks the rules that PostgreSQL itself enforces."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as Db

from raaey_api.models import (
    Alert,
    AlertDelivery,
    AlertKind,
    AlertStatus,
    Base,
    DeliveryStatus,
    Device,
    DeviceKind,
    Event,
    EventKind,
    Home,
    HomeMember,
    LinkCode,
    Reminder,
    ReminderStatus,
    Resolution,
    RoutineItem,
    RoutineType,
    Session,
    User,
)

pytestmark = pytest.mark.database

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)


def alembic_config(url: str) -> Config:
    config = Config(Path(__file__).parents[1] / "alembic.ini")
    config.attributes["url"] = url
    return config


@pytest.fixture(scope="module")
def engine(database_url: str) -> Iterator[Engine]:
    # These tests delete everything, so never run them on a normal database.
    assert (make_url(database_url).database or "").endswith("_test")
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(database_url), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Db]:
    """A session whose changes are undone after each test."""
    with engine.connect() as connection, connection.begin() as transaction:
        with Db(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


def add_user(db: Db, phone: str = "+201012345678") -> User:
    user = User(firebase_uid=uuid4().hex, phone=phone)
    db.add(user)
    db.flush()
    return user


def add_home(db: Db) -> Home:
    home = Home()
    db.add(home)
    db.flush()
    return home


def add_device(db: Db, home: Home, kind: DeviceKind = DeviceKind.CAMERA) -> Device:
    device = Device(home_id=home.id, kind=kind, name="Living room", key_hash=uuid4().hex)
    db.add(device)
    db.flush()
    return device


def add_item(db: Db, home: Home, **values: object) -> RoutineItem:
    defaults: dict[str, object] = {
        "home_id": home.id,
        "type": RoutineType.MED,
        "name": "Concor 5 mg",
        "minute_of_day": 14 * 60,
        "days": [0, 1, 2, 3, 4, 5, 6],
    }
    item = RoutineItem(**(defaults | values))
    db.add(item)
    db.flush()
    return item


def make_alert(home_id: UUID, device_id: UUID, **values: object) -> Alert:
    defaults: dict[str, object] = {
        "home_id": home_id,
        "device_id": device_id,
        "source_event_id": uuid4(),
        "kind": AlertKind.FALL,
        "occurred_at": NOW,
    }
    return Alert(**(defaults | values))


def refused(db: Db, row: Base, rule: str) -> None:
    """The database must refuse this row, because of this rule."""
    with pytest.raises(IntegrityError) as error, db.begin_nested():
        db.add(row)
        db.flush()
    assert rule in str(error.value.orig)


def test_migrations_match_the_models_and_can_be_undone(engine: Engine, database_url: str) -> None:
    config = alembic_config(database_url)
    command.check(config)
    command.downgrade(config, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]
    command.upgrade(config, "head")
    assert set(inspect(engine).get_table_names()) == {*Base.metadata.tables, "alembic_version"}


def test_defaults(db: Db) -> None:
    home = add_home(db)
    device = add_device(db, home)
    alert = make_alert(home.id, device.id)
    db.add(alert)
    db.flush()
    for row in (home, device, alert):
        db.refresh(row)
    assert home.timezone == "Africa/Cairo"
    assert device.paused is False
    assert alert.status is AlertStatus.OPEN
    assert alert.occurred_at == NOW


def test_one_home_cannot_use_another_homes_records(db: Db) -> None:
    ours, theirs = add_home(db), add_home(db)
    their_camera = add_device(db, theirs)
    their_item = add_item(db, theirs)
    their_alert = make_alert(theirs.id, their_camera.id)
    db.add(their_alert)
    db.flush()

    refused(db, make_alert(ours.id, their_camera.id), "fk_alerts_home_id_device_id")
    refused(
        db,
        Reminder(
            home_id=ours.id,
            routine_item_id=their_item.id,
            item_name="x",
            due_at=NOW,
            next_attempt_at=NOW,
        ),
        "fk_reminders_home_id_routine_item_id",
    )
    refused(
        db,
        Event(home_id=ours.id, kind=EventKind.FALSE_ALARM, alert_id=their_alert.id),
        "fk_events_home_id_alert_id",
    )
    refused(
        db,
        Event(home_id=ours.id, kind=EventKind.SAID_FINE, actor_device_id=their_camera.id),
        "fk_events_home_id_actor_device_id",
    )


def test_the_same_event_sent_twice_is_one_alert(db: Db) -> None:
    home = add_home(db)
    camera = add_device(db, home)
    event_id = uuid4()
    db.add(make_alert(home.id, camera.id, source_event_id=event_id))
    db.flush()
    refused(
        db,
        make_alert(home.id, camera.id, source_event_id=event_id),
        "uq_alerts_device_id_source_event_id",
    )


@pytest.mark.parametrize(
    ("values", "rule"),
    [
        ({"score": 1.5}, "ck_alerts_score_range"),
        ({"status": AlertStatus.RESOLVED}, "ck_alerts_resolved_complete"),
        ({"resolved_at": NOW}, "ck_alerts_resolved_complete"),
        ({"resolution": Resolution.HANDLED}, "ck_alerts_resolved_complete"),
        ({"status": AlertStatus.ACKNOWLEDGED}, "ck_alerts_acknowledged_has_time"),
    ],
)
def test_half_finished_alerts_are_refused(db: Db, values: dict[str, object], rule: str) -> None:
    home = add_home(db)
    refused(db, make_alert(home.id, add_device(db, home).id, **values), rule)


def test_a_new_kind_needs_a_migration(db: Db) -> None:
    home = add_home(db)
    camera = add_device(db, home)
    with pytest.raises(IntegrityError, match="ck_alerts_kind"), db.begin_nested():
        db.execute(
            text(
                "INSERT INTO alerts (id, home_id, device_id, source_event_id, kind, occurred_at)"
                " VALUES (:id, :home, :device, :event, 'gas', now())"
            ),
            {"id": uuid4(), "home": home.id, "device": camera.id, "event": uuid4()},
        )


def test_a_home_has_one_linked_parent_phone_but_many_cameras(db: Db) -> None:
    home = add_home(db)
    add_device(db, home)
    add_device(db, home)
    old_phone = add_device(db, home, DeviceKind.PARENT_PHONE)
    new_phone = Device(home_id=home.id, kind=DeviceKind.PARENT_PHONE, name="Phone", key_hash="new")
    refused(db, new_phone, "uq_devices_one_parent_phone")

    old_phone.revoked_at = NOW
    db.flush()
    add_device(db, home, DeviceKind.PARENT_PHONE)


@pytest.mark.parametrize(
    "phone", ["01012345678", "+0101234567", "+20 1012345678", "", "+2010abc4567"]
)
def test_phone_numbers_must_be_international(db: Db, phone: str) -> None:
    refused(db, User(firebase_uid="uid", phone=phone), "ck_users_phone_format")


def test_one_account_per_phone_number(db: Db) -> None:
    add_user(db)
    refused(db, User(firebase_uid="other", phone="+201012345678"), "uq_users_phone")


@pytest.mark.parametrize(
    ("values", "rule"),
    [
        ({"minute_of_day": 1440}, "minute_of_day_range"),
        ({"minute_of_day": -1}, "minute_of_day_range"),
        ({"days": []}, "days_valid"),
        ({"days": [7]}, "days_valid"),
        ({"days": [None]}, "days_valid"),
        ({"type": RoutineType.CUSTOM}, "custom_type_named"),
        ({"custom_type": "Physio"}, "custom_type_named"),
    ],
)
def test_impossible_routine_items_are_refused(db: Db, values: dict[str, object], rule: str) -> None:
    home = add_home(db)
    with pytest.raises(IntegrityError, match=rule), db.begin_nested():
        add_item(db, home, **values)


def test_a_reminder_is_made_once_and_taken_needs_a_time(db: Db) -> None:
    home = add_home(db)
    item = add_item(db, home)

    def reminder(**values: object) -> Reminder:
        defaults: dict[str, object] = {
            "home_id": home.id,
            "routine_item_id": item.id,
            "item_name": item.name,
            "due_at": NOW,
            "next_attempt_at": NOW,
        }
        return Reminder(**(defaults | values))

    db.add(reminder())
    db.flush()
    refused(db, reminder(), "uq_reminders_routine_item_id_due_at")
    later = NOW + timedelta(days=1)
    refused(db, reminder(due_at=later, status=ReminderStatus.TAKEN), "ck_reminders_taken_has_time")


def test_two_contacts_can_swap_places_but_not_share_one(db: Db) -> None:
    home = add_home(db)
    ahmed = HomeMember(home_id=home.id, user_id=add_user(db).id, alert_order=1)
    sara = HomeMember(home_id=home.id, user_id=add_user(db, "+201112345678").id, alert_order=2)
    db.add_all([ahmed, sara])
    db.flush()

    ahmed.alert_order, sara.alert_order = 2, 1
    db.flush()
    db.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))

    with pytest.raises(IntegrityError, match="alert_order"), db.begin_nested():
        db.execute(text("UPDATE home_members SET alert_order = 1"))


def test_link_codes_and_sessions_must_expire_later(db: Db) -> None:
    home = add_home(db)
    past = NOW - timedelta(days=365)
    refused(
        db,
        LinkCode(home_id=home.id, kind=DeviceKind.CAMERA, code_hash="a", expires_at=past),
        "ck_link_codes_expires_later",
    )
    refused(
        db,
        Session(user_id=add_user(db).id, token_hash="a", expires_at=past),
        "ck_sessions_expires_later",
    )


def test_deleting_a_home_deletes_all_its_data_but_not_the_people(db: Db) -> None:
    home, other_home = add_home(db), add_home(db)
    user = add_user(db)
    camera = add_device(db, home)
    item = add_item(db, home)
    alert = make_alert(home.id, camera.id)
    db.add_all([alert, HomeMember(home_id=home.id, user_id=user.id, alert_order=1)])
    db.flush()
    db.add_all(
        [
            Reminder(
                home_id=home.id,
                routine_item_id=item.id,
                item_name=item.name,
                due_at=NOW,
                next_attempt_at=NOW,
            ),
            AlertDelivery(
                alert_id=alert.id, user_id=user.id, attempt=1, status=DeliveryStatus.SENT
            ),
            Event(
                home_id=home.id,
                kind=EventKind.ASKED_HELP,
                actor_device_id=camera.id,
                alert_id=alert.id,
            ),
        ]
    )
    db.flush()

    db.execute(text("DELETE FROM homes WHERE id = :id"), {"id": home.id})
    db.expire_all()
    for table in (Device, RoutineItem, Reminder, Alert, AlertDelivery, Event, HomeMember):
        assert db.scalars(select(table)).all() == []
    assert db.scalars(select(Home.id)).all() == [other_home.id]
    assert db.scalars(select(User.id)).all() == [user.id]


def test_alert_history_survives_when_a_caregiver_leaves(db: Db) -> None:
    home = add_home(db)
    user = add_user(db)
    alert = make_alert(
        home.id,
        add_device(db, home).id,
        status=AlertStatus.RESOLVED,
        resolved_at=NOW,
        resolved_by=user.id,
        resolution=Resolution.FALSE_ALARM,
    )
    db.add(alert)
    db.flush()
    db.execute(text("DELETE FROM users WHERE id = :id"), {"id": user.id})
    db.refresh(alert)
    assert alert.resolved_by is None
    assert alert.resolution is Resolution.FALSE_ALARM
