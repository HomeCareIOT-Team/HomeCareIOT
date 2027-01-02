"""The caregiver's profile, homes, and the devices linked to them."""

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from raaey_api.dependencies import CurrentCaregiver, Db, LimiterDep, MemberHome, SecretsDep
from raaey_api.errors import ApiError
from raaey_api.live import Topic, announce
from raaey_api.models import Device, DeviceKind, Gender, Home, HomeMember, LinkCode, User
from raaey_api.security import new_link_code

router = APIRouter(tags=["homes"])

LINK_CODE_LIFETIME = timedelta(minutes=30)

# No control characters: PostgreSQL can't store a null, and the rest are never
# part of a name.
Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\x00-\x1f\x7f]+$"
    ),
]


PhoneNumber = Annotated[str, StringConstraints(pattern=r"^\+[1-9][0-9]{7,14}$")]


class HomeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parent_name: str | None
    parent_gender: Gender | None
    parent_phone: str | None
    timezone: str


class Me(BaseModel):
    id: UUID
    name: str | None
    phone: str
    homes: list[HomeOut]


class NameChange(BaseModel):
    name: Name


class HomeChange(BaseModel):
    """Only what is sent changes. A number can be removed, a name can't."""

    parent_name: Name = ""
    parent_gender: Gender = Gender.FEMALE
    parent_phone: PhoneNumber | None = None


class LinkCodeRequest(BaseModel):
    kind: DeviceKind


class LinkCodeOut(BaseModel):
    code: str
    expires_at: datetime


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: DeviceKind
    name: str
    room: str | None
    paused: bool
    last_seen_at: datetime | None


async def _me(db: Db, user: User) -> Me:
    homes = await db.scalars(
        select(Home)
        .join(HomeMember, HomeMember.home_id == Home.id)
        .where(HomeMember.user_id == user.id)
        .order_by(HomeMember.created_at, Home.id)
    )
    return Me(
        id=user.id,
        name=user.name,
        phone=user.phone,
        homes=[HomeOut.model_validate(home) for home in homes],
    )


@router.get("/me")
async def get_me(caregiver: CurrentCaregiver, db: Db) -> Me:
    return await _me(db, caregiver.user)


@router.patch("/me")
async def change_my_name(body: NameChange, caregiver: CurrentCaregiver, db: Db) -> Me:
    caregiver.user.name = body.name
    me = await _me(db, caregiver.user)
    for home in me.homes:
        await announce(db, home.id, Topic.HOME)
    return me


@router.patch("/homes/{home_id}")
async def change_home(body: HomeChange, home: MemberHome, db: Db) -> HomeOut:
    for field in body.model_fields_set:
        setattr(home, field, getattr(body, field))
    await announce(db, home.id, Topic.HOME)
    return HomeOut.model_validate(home)


@router.post("/homes/{home_id}/link-codes", status_code=201)
async def create_link_code(
    body: LinkCodeRequest,
    home: MemberHome,
    caregiver: CurrentCaregiver,
    db: Db,
    secrets: SecretsDep,
    limiter: LimiterDep,
) -> LinkCodeOut:
    """A code to type on Mom's phone or the camera. Making a new one cancels
    the last one of the same kind."""
    await limiter.hit_within(
        db, "link-code", str(caregiver.user.id), limit=20, period=timedelta(hours=1)
    )
    now = datetime.now(UTC)
    await db.execute(
        delete(LinkCode).where(
            LinkCode.used_at.is_(None),
            (LinkCode.expires_at <= now)
            | ((LinkCode.home_id == home.id) & (LinkCode.kind == body.kind)),
        )
    )
    expires_at = now + LINK_CODE_LIFETIME
    for _ in range(5):
        code = new_link_code()
        try:
            async with db.begin_nested():
                db.add(
                    LinkCode(
                        home_id=home.id,
                        kind=body.kind,
                        code_hash=secrets.keyed_hash("link-code", code),
                        expires_at=expires_at,
                    )
                )
        except IntegrityError:
            continue  # another home is using this code right now
        return LinkCodeOut(code=code, expires_at=expires_at)
    raise ApiError(503, "try_again", "Could not make a code")


@router.get("/homes/{home_id}/devices")
async def list_devices(home: MemberHome, db: Db) -> list[DeviceOut]:
    devices = await db.scalars(
        select(Device)
        .where(Device.home_id == home.id, Device.revoked_at.is_(None))
        .order_by(Device.created_at, Device.id)
    )
    return [DeviceOut.model_validate(device) for device in devices]


@router.delete("/homes/{home_id}/devices/{device_id}", status_code=204)
async def unlink_device(device_id: UUID, home: MemberHome, db: Db) -> None:
    """The device's key stops working at once."""
    device = await db.scalar(
        select(Device).where(
            Device.id == device_id, Device.home_id == home.id, Device.revoked_at.is_(None)
        )
    )
    if device is None:
        raise ApiError(404, "not_found", "Device not found")
    device.revoked_at = datetime.now(UTC)
    device.push_token = None
    await announce(db, home.id, Topic.DEVICES)
