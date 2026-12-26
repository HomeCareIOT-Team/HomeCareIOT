"""Help requests and possible falls: raising, answering and closing them."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from raaey_api.api.homes import Name
from raaey_api.dependencies import CurrentCaregiver, CurrentDevice, Db, MemberHome, ParentPhone
from raaey_api.errors import ApiError
from raaey_api.live import Topic, announce
from raaey_api.models import (
    Alert,
    AlertKind,
    AlertStatus,
    DeviceKind,
    Event,
    EventKind,
    Home,
    Resolution,
    User,
)

router = APIRouter(tags=["alerts"])

# Each kind of device can raise one kind of alert.
KIND_BY_DEVICE = {DeviceKind.PARENT_PHONE: AlertKind.HELP, DeviceKind.CAMERA: AlertKind.FALL}

# Presses this close together are one request. Later ones are news again.
JOIN_WITHIN = timedelta(minutes=10)
OLDEST_BELIEVABLE = timedelta(days=7)


class NewAlert(BaseModel):
    event_id: Annotated[
        UUID, Field(description="Made by the device, once per event. Send the same one on retries")
    ]
    kind: AlertKind
    occurred_at: AwareDatetime
    room: Name | None = None
    score: Annotated[float, Field(ge=0, le=1)] | None = None
    model_version: Annotated[Name, Field(max_length=64)] | None = None


class AlertOut(BaseModel):
    id: UUID
    kind: AlertKind
    status: AlertStatus
    occurred_at: datetime
    room: str | None
    acknowledged_at: datetime | None
    # The caregiver's name, if they have set one.
    acknowledged_by: str | None
    resolved_at: datetime | None
    resolution: Resolution | None


class Resolve(BaseModel):
    resolution: Literal[Resolution.HANDLED, Resolution.FALSE_ALARM]


class EventOut(BaseModel):
    id: UUID
    kind: EventKind
    created_at: datetime
    by_caregiver: str | None
    by_parent: bool
    alert_id: UUID | None
    detail: str | None


async def _alerts(db: AsyncSession, *where: ColumnElement[bool], limit: int = 1) -> list[AlertOut]:
    rows = await db.execute(
        select(Alert, User.name)
        .outerjoin(User, User.id == Alert.acknowledged_by)
        .where(*where)
        .order_by(Alert.occurred_at.desc(), Alert.id)
        .limit(limit)
    )
    return [
        AlertOut(
            id=alert.id,
            kind=alert.kind,
            status=alert.status,
            occurred_at=alert.occurred_at,
            room=alert.room,
            acknowledged_at=alert.acknowledged_at,
            acknowledged_by=name,
            resolved_at=alert.resolved_at,
            resolution=alert.resolution,
        )
        for alert, name in rows
    ]


async def _lock_alert(db: AsyncSession, home_id: UUID, alert_id: UUID) -> Alert:
    """The alert, held so that two answers at once are handled one by one."""
    alert = await db.scalar(
        select(Alert).where(Alert.id == alert_id, Alert.home_id == home_id).with_for_update()
    )
    if alert is None:
        raise ApiError(404, "not_found", "Alert not found")
    return alert


def _believable(occurred_at: datetime) -> datetime:
    """A Raspberry Pi has no clock battery, so after a power cut it may think
    it is 1970. When the time can't be right, use ours."""
    now = datetime.now(UTC)
    return occurred_at if now - OLDEST_BELIEVABLE <= occurred_at <= now else now


def _resolve(alert: Alert, resolution: Resolution, by: UUID | None = None) -> None:
    alert.status = AlertStatus.RESOLVED
    alert.resolution = resolution
    alert.resolved_at = datetime.now(UTC)
    alert.resolved_by = by


# --------------------------------------------- from Mom's phone and the camera


@router.post("/device/alerts", status_code=201)
async def raise_alert(
    body: NewAlert, device: CurrentDevice, db: Db, response: Response
) -> AlertOut:
    """Ask for help, or report a possible fall.

    Safe to repeat until it answers. Never limited: a request for help must
    always get through. While one is still open, more of the same kind join it
    and the caregivers' phones are nudged again.
    """
    if body.kind is not KIND_BY_DEVICE[device.kind]:
        raise ApiError(403, "not_allowed", "This device can't raise this kind of alert")
    occurred_at = _believable(body.occurred_at)
    # One at a time for each home, so two presses can't make two alerts.
    await db.execute(select(Home.id).where(Home.id == device.home_id).with_for_update())
    existing = await db.scalar(
        select(Alert.id)
        .where(
            Alert.home_id == device.home_id,
            ((Alert.device_id == device.id) & (Alert.source_event_id == body.event_id))
            | (
                (Alert.kind == body.kind)
                & (Alert.status == AlertStatus.OPEN)
                & Alert.occurred_at.between(occurred_at - JOIN_WITHIN, occurred_at + JOIN_WITHIN)
            ),
        )
        # A repeat of the same event wins over joining an open alert.
        .order_by((Alert.source_event_id == body.event_id).desc(), Alert.created_at)
        .limit(1)
    )
    if existing:
        response.status_code = 200
        alert_id = existing
    else:
        alert = Alert(
            home_id=device.home_id,
            device_id=device.id,
            source_event_id=body.event_id,
            kind=body.kind,
            occurred_at=occurred_at,
            room=body.room or device.room,
            score=body.score,
            model_version=body.model_version,
        )
        db.add(alert)
        await db.flush()
        alert_id = alert.id
        if body.kind is AlertKind.HELP:
            db.add(
                Event(
                    home_id=device.home_id,
                    kind=EventKind.ASKED_HELP,
                    actor_device_id=device.id,
                    alert_id=alert_id,
                )
            )
    await announce(db, device.home_id, Topic.ALERTS)
    return (await _alerts(db, Alert.id == alert_id))[0]


@router.get("/device/alerts")
async def alerts_for_parent(phone: ParentPhone, db: Db) -> list[AlertOut]:
    """What Mom's phone should show now: "Are you okay?" after a possible fall,
    or who has seen her request."""
    return await _alerts(
        db, Alert.home_id == phone.home_id, Alert.status != AlertStatus.RESOLVED, limit=20
    )


@router.post("/device/alerts/{alert_id}/fine")
async def parent_is_fine(alert_id: UUID, phone: ParentPhone, db: Db) -> AlertOut:
    """Mom says she is fine. Caregivers see that it was her answer."""
    alert = await _lock_alert(db, phone.home_id, alert_id)
    if alert.status is not AlertStatus.RESOLVED:
        _resolve(alert, Resolution.PARENT_FINE)
        db.add(
            Event(
                home_id=phone.home_id,
                kind=EventKind.SAID_FINE,
                actor_device_id=phone.id,
                alert_id=alert.id,
            )
        )
        await db.flush()
        await announce(db, phone.home_id, Topic.ALERTS)
    return (await _alerts(db, Alert.id == alert_id))[0]


# ---------------------------------------------------------- for the caregiver


Limit = Annotated[int, Query(ge=1, le=100)]


@router.get("/homes/{home_id}/alerts")
async def list_alerts(
    home: MemberHome, db: Db, active: bool = False, limit: Limit = 50
) -> list[AlertOut]:
    """Newest first. `active=true` leaves out the resolved ones."""
    where = [Alert.home_id == home.id]
    if active:
        where.append(Alert.status != AlertStatus.RESOLVED)
    return await _alerts(db, *where, limit=limit)


@router.post("/homes/{home_id}/alerts/{alert_id}/acknowledge")
async def acknowledge(
    alert_id: UUID, home: MemberHome, caregiver: CurrentCaregiver, db: Db
) -> AlertOut:
    """ "I've seen it." Mom's phone shows who. The first caregiver counts."""
    alert = await _lock_alert(db, home.id, alert_id)
    if alert.status is AlertStatus.OPEN:
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_at = datetime.now(UTC)
        alert.acknowledged_by = caregiver.user.id
        await db.flush()
        await announce(db, home.id, Topic.ALERTS)
    return (await _alerts(db, Alert.id == alert_id))[0]


@router.post("/homes/{home_id}/alerts/{alert_id}/resolve")
async def resolve(
    alert_id: UUID, body: Resolve, home: MemberHome, caregiver: CurrentCaregiver, db: Db
) -> AlertOut:
    """Close the alert. The first answer counts, and repeating is safe."""
    alert = await _lock_alert(db, home.id, alert_id)
    if alert.status is not AlertStatus.RESOLVED:
        _resolve(alert, body.resolution, caregiver.user.id)
        if body.resolution is Resolution.FALSE_ALARM:
            db.add(
                Event(
                    home_id=home.id,
                    kind=EventKind.FALSE_ALARM,
                    actor_user_id=caregiver.user.id,
                    alert_id=alert.id,
                )
            )
        await db.flush()
        await announce(db, home.id, Topic.ALERTS)
    return (await _alerts(db, Alert.id == alert_id))[0]


@router.get("/homes/{home_id}/events")
async def timeline(
    home: MemberHome, db: Db, before: AwareDatetime | None = None, limit: Limit = 50
) -> list[EventOut]:
    """The timeline, newest first. For the next page, pass the last created_at
    as `before`."""
    query = (
        select(Event, User.name)
        .outerjoin(User, User.id == Event.actor_user_id)
        .where(Event.home_id == home.id)
        .order_by(Event.created_at.desc(), Event.id)
        .limit(limit)
    )
    if before:
        query = query.where(Event.created_at < before)
    return [
        EventOut(
            id=event.id,
            kind=event.kind,
            created_at=event.created_at,
            by_caregiver=name,
            by_parent=event.actor_device_id is not None,
            alert_id=event.alert_id,
            detail=event.detail,
        )
        for event, name in await db.execute(query)
    ]
