"""Medicines and routine: the caregiver fills it in, the parent's phone answers.

Times are local to the home. Each item also says how it stands today, so both
apps agree on when it is due even when the caregiver is in another country.
"""

from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from raaey_api.api.homes import Name
from raaey_api.dependencies import CurrentCaregiver, Db, MemberHome, ParentPhone
from raaey_api.errors import ApiError
from raaey_api.live import Topic, announce
from raaey_api.models import (
    Device,
    DeviceKind,
    Event,
    EventKind,
    Home,
    Reminder,
    ReminderStatus,
    RoutineItem,
    RoutineType,
)

router = APIRouter(tags=["routine"])

MAX_ITEMS = 100
LATER = timedelta(minutes=30)
# How long after midnight last evening's item can still be answered.
STILL_TONIGHT = timedelta(hours=2)
# "I took it" can come a little early, or days late from a phone without internet.
EARLIEST_ANSWER = timedelta(hours=2)
LATEST_ANSWER = timedelta(days=7)

ItemName = Annotated[Name, StringConstraints(max_length=120)]
Day = Annotated[int, Field(ge=0, le=6)]


class ItemChange(BaseModel):
    type: RoutineType
    custom_type: Name | None = None
    name: ItemName
    minute_of_day: Annotated[int, Field(ge=0, le=1439)]
    days: Annotated[set[Day], Field(min_length=1, description="0 is Saturday")]
    remind: bool

    @model_validator(mode="after")
    def _custom_type_is_named(self) -> Self:
        if (self.type is RoutineType.CUSTOM) != (self.custom_type is not None):
            raise ValueError("custom_type goes with type custom, and only with it")
        return self


class Today(BaseModel):
    """How an item stands today."""

    due_at: datetime
    status: ReminderStatus
    # When the parent's phone should ask. Later than due_at after "Later".
    remind_at: datetime
    taken_at: datetime | None


class ItemOut(BaseModel):
    id: UUID
    type: RoutineType
    custom_type: str | None
    name: str
    minute_of_day: int
    days: list[int]
    remind: bool
    # Null when it isn't due today.
    today: Today | None


class AnswerKind(StrEnum):
    TAKEN = "taken"
    LATER = "later"


class Answer(BaseModel):
    due_at: Annotated[AwareDatetime, Field(description="From today.due_at")]
    answer: AnswerKind
    at: Annotated[AwareDatetime, Field(description="When it was pressed")]


def _due(item: RoutineItem, day: date, zone: ZoneInfo) -> datetime:
    at = time(item.minute_of_day // 60, item.minute_of_day % 60)
    return datetime.combine(day, at, zone).astimezone(UTC)


def _row_for(
    rows: Sequence[Reminder], day: date, due_at: datetime, zone: ZoneInfo
) -> Reminder | None:
    """What is known about one item on one day. Once taken, moving the item to
    another time must not ask for a second dose."""
    for row in rows:
        if row.status is ReminderStatus.TAKEN and row.due_at.astimezone(zone).date() == day:
            return row
    return next((row for row in rows if row.due_at == due_at), None)


def _today(
    item: RoutineItem, rows: Sequence[Reminder], now: datetime, zone: ZoneInfo
) -> Today | None:
    today = now.astimezone(zone).date()
    for day in (today - timedelta(days=1), today):
        if (day.weekday() + 2) % 7 not in item.days:
            continue
        due_at = _due(item, day, zone)
        row = _row_for(rows, day, due_at, zone)
        taken = row is not None and row.status is ReminderStatus.TAKEN
        if day < today and (taken or now - due_at > STILL_TONIGHT):
            continue
        if row is None and due_at < item.scheduled_at:
            continue  # its time had already passed when it was added
        return Today(
            due_at=row.due_at if row else due_at,
            status=row.status if row else ReminderStatus.PENDING,
            remind_at=row.next_attempt_at if row else due_at,
            taken_at=row.taken_at if row else None,
        )
    return None


async def _items(db: AsyncSession, home_id: UUID, item_id: UUID | None = None) -> list[ItemOut]:
    zone = ZoneInfo((await db.scalars(select(Home.timezone).where(Home.id == home_id))).one())
    now = datetime.now(UTC)
    where = [RoutineItem.home_id == home_id, RoutineItem.deleted_at.is_(None)]
    if item_id:
        where.append(RoutineItem.id == item_id)
    items = (
        await db.scalars(
            select(RoutineItem)
            .where(*where)
            .order_by(RoutineItem.minute_of_day, RoutineItem.created_at, RoutineItem.id)
        )
    ).all()
    rows: defaultdict[UUID, list[Reminder]] = defaultdict(list)
    for row in await db.scalars(
        select(Reminder).where(
            Reminder.home_id == home_id,
            Reminder.due_at.between(now - timedelta(days=2), now + timedelta(days=2)),
        )
    ):
        rows[row.routine_item_id].append(row)
    return [
        ItemOut(
            id=item.id,
            type=item.type,
            custom_type=item.custom_type,
            name=item.name,
            minute_of_day=item.minute_of_day,
            days=sorted(item.days),
            remind=item.remind,
            today=_today(item, rows[item.id], now, zone),
        )
        for item in items
    ]


async def _lock(db: AsyncSession, home_id: UUID) -> None:
    """One change at a time for each home."""
    await db.execute(select(Home.id).where(Home.id == home_id).with_for_update())


async def _find(db: AsyncSession, home_id: UUID, item_id: UUID) -> RoutineItem:
    item = await db.scalar(
        select(RoutineItem).where(RoutineItem.id == item_id, RoutineItem.home_id == home_id)
    )
    if item is None:
        raise ApiError(404, "not_found", "Routine item not found")
    return item


# ------------------------------------------------------------ for the caregiver


@router.get("/homes/{home_id}/routine")
async def list_routine(home: MemberHome, db: Db) -> list[ItemOut]:
    return await _items(db, home.id)


@router.put("/homes/{home_id}/routine/{item_id}")
async def save_item(
    item_id: UUID, body: ItemChange, home: MemberHome, caregiver: CurrentCaregiver, db: Db
) -> ItemOut:
    """Add an item or change it. The app makes the ID, so repeating is safe."""
    await _lock(db, home.id)
    now = datetime.now(UTC)
    item = await db.get(RoutineItem, item_id)
    if item and (item.home_id != home.id or item.deleted_at):
        raise ApiError(404, "not_found", "Routine item not found")
    values = body.model_dump() | {"days": sorted(body.days)}
    before = {name: getattr(item, name) for name in values} if item else {}
    changed = {name for name, value in values.items() if before.get(name, ...) != value}
    if item is None:
        count = await db.scalar(
            select(func.count())
            .select_from(RoutineItem)
            .where(RoutineItem.home_id == home.id, RoutineItem.deleted_at.is_(None))
        )
        if (count or 0) >= MAX_ITEMS:
            raise ApiError(409, "routine_full", "Too many routine items")
        item = RoutineItem(id=item_id, home_id=home.id, scheduled_at=now, **values)
        db.add(item)
    elif changed:
        for name, value in values.items():
            setattr(item, name, value)
        if changed & {"minute_of_day", "days"} or (body.remind and "remind" in changed):
            item.scheduled_at = now
    if changed - {"remind"}:
        db.add(
            Event(
                home_id=home.id,
                kind=EventKind.ROUTINE_UPDATED,
                actor_user_id=caregiver.user.id,
                detail=body.name,
            )
        )
    await db.flush()
    if changed:
        await announce(db, home.id, Topic.ROUTINE)
    return (await _items(db, home.id, item_id))[0]


@router.delete("/homes/{home_id}/routine/{item_id}", status_code=204)
async def remove_item(item_id: UUID, home: MemberHome, db: Db) -> None:
    await _lock(db, home.id)
    item = await _find(db, home.id, item_id)
    if item.deleted_at is None:
        item.deleted_at = datetime.now(UTC)
        await announce(db, home.id, Topic.ROUTINE)


@router.post("/homes/{home_id}/routine/{item_id}/remind")
async def remind_now(
    item_id: UUID, home: MemberHome, caregiver: CurrentCaregiver, db: Db
) -> ItemOut:
    """Ask again on the parent's phone, for something due and not confirmed."""
    await _lock(db, home.id)
    item = next(iter(await _items(db, home.id, item_id)), None)
    if item is None:
        raise ApiError(404, "not_found", "Routine item not found")
    now = datetime.now(UTC)
    if item.today is None or item.today.due_at > now:
        raise ApiError(409, "not_due", "This isn't due now")
    phone = await db.scalar(
        select(Device.id).where(
            Device.home_id == home.id,
            Device.kind == DeviceKind.PARENT_PHONE,
            Device.revoked_at.is_(None),
        )
    )
    if phone is None:
        raise ApiError(409, "no_phone", "No parent phone is linked")
    just_sent = item.today.status is ReminderStatus.SENT and (
        now - item.today.remind_at < timedelta(minutes=1)
    )
    if item.today.status is ReminderStatus.TAKEN or just_sent:
        return item
    row = await _reminder(db, home.id, item.id, item.name, item.today.due_at)
    row.status = ReminderStatus.SENT
    row.next_attempt_at = now
    db.add(
        Event(
            home_id=home.id,
            kind=EventKind.REMINDER_SENT,
            actor_user_id=caregiver.user.id,
            detail=item.name,
        )
    )
    await db.flush()
    await announce(db, home.id, Topic.ROUTINE)
    return (await _items(db, home.id, item_id))[0]


async def _reminder(
    db: AsyncSession, home_id: UUID, item_id: UUID, name: str, due_at: datetime
) -> Reminder:
    row = await db.scalar(
        select(Reminder).where(Reminder.routine_item_id == item_id, Reminder.due_at == due_at)
    )
    if row is None:
        row = Reminder(
            home_id=home_id,
            routine_item_id=item_id,
            item_name=name,
            due_at=due_at,
            next_attempt_at=due_at,
            status=ReminderStatus.PENDING,
        )
        db.add(row)
    return row


# -------------------------------------------------------- for the parent's phone


@router.get("/device/routine")
async def routine_for_parent(phone: ParentPhone, db: Db) -> list[ItemOut]:
    return await _items(db, phone.home_id)


@router.post("/device/routine/{item_id}/answer", status_code=204)
async def answer(item_id: UUID, body: Answer, phone: ParentPhone, db: Db) -> None:
    """ "I took it" or "Later". Safe to repeat.

    Also accepted for an item that was changed or removed since: what was taken
    was taken, and the caregiver must know.
    """
    now = datetime.now(UTC)
    if not now - LATEST_ANSWER <= body.due_at <= now + EARLIEST_ANSWER:
        raise ApiError(409, "not_due", "This isn't due now")
    await _lock(db, phone.home_id)
    item = await _find(db, phone.home_id, item_id)
    home = (await db.scalars(select(Home).where(Home.id == phone.home_id))).one()
    zone = ZoneInfo(home.timezone)
    # The phone's clock may be wrong.
    at = body.at if body.due_at - EARLIEST_ANSWER <= body.at <= now else now
    rows = (await db.scalars(select(Reminder).where(Reminder.routine_item_id == item.id))).all()
    day = body.due_at.astimezone(zone).date()
    row = _row_for(rows, day, body.due_at, zone)
    if row and row.status is ReminderStatus.TAKEN:
        return
    row = row or await _reminder(db, home.id, item.id, item.name, body.due_at)
    if body.answer is AnswerKind.TAKEN:
        row.status = ReminderStatus.TAKEN
        row.taken_at = at
        kind = EventKind.MED_TAKEN
    else:
        if row.status is ReminderStatus.SNOOZED and row.next_attempt_at == at + LATER:
            return  # the same answer again
        row.status = ReminderStatus.SNOOZED
        row.next_attempt_at = at + LATER
        kind = EventKind.REMIND_LATER
    if item.type is RoutineType.MED:
        db.add(Event(home_id=home.id, kind=kind, actor_device_id=phone.id, detail=row.item_name))
    await announce(db, home.id, Topic.ROUTINE)
