"""What Mom's phone and the camera can do."""

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select, update

from raaey_api.api.homes import Name
from raaey_api.dependencies import (
    ClientAddress,
    CurrentDevice,
    Db,
    LimiterDep,
    SecretsDep,
)
from raaey_api.errors import ApiError
from raaey_api.live import Topic, announce
from raaey_api.models import Device, DeviceKind, Gender, Home, HomeMember, LinkCode, User
from raaey_api.security import hash_token, new_device_key

router = APIRouter(prefix="/device", tags=["devices"])


class LinkRequest(BaseModel):
    code: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]
    kind: DeviceKind
    name: Name
    room: Name | None = None


class Linked(BaseModel):
    device_id: UUID
    device_key: str


class Contact(BaseModel):
    # Null until the caregiver has given a name.
    name: str | None
    phone: str


class DeviceHome(BaseModel):
    device_id: UUID
    kind: DeviceKind
    paused: bool
    parent_name: str | None
    parent_gender: Gender | None
    timezone: str
    # In alert order. Only Mom's phone gets these, so she can call.
    caregivers: list[Contact]


@router.post("/link", status_code=201)
async def link(
    body: LinkRequest, db: Db, secrets: SecretsDep, limiter: LimiterDep, address: ClientAddress
) -> Linked:
    """Trade a link code for this device's own key.

    The key is shown only here, so the device must keep it safe. The device
    counts as connected once it uses the key, not before: this answer can get
    lost on the way.
    """
    await limiter.hit("link", address, limit=10, period=timedelta(minutes=15))
    # A second limit for everyone together stops guessing from many addresses.
    await limiter.hit("link", "everyone", limit=300, period=timedelta(hours=1))
    now = datetime.now(UTC)
    code = await db.scalar(
        select(LinkCode)
        .where(
            LinkCode.code_hash == secrets.keyed_hash("link-code", body.code),
            LinkCode.kind == body.kind,
            LinkCode.used_at.is_(None),
            LinkCode.expires_at > now,
        )
        .with_for_update()
    )
    if code is None:
        raise ApiError(400, "wrong_code", "The code is wrong, already used or too old")
    code.used_at = now
    if body.kind is DeviceKind.PARENT_PHONE:
        # A home has one parent phone, so a new one takes over from the old one.
        await db.execute(select(Home.id).where(Home.id == code.home_id).with_for_update())
        await db.execute(
            update(Device)
            .where(
                Device.home_id == code.home_id,
                Device.kind == DeviceKind.PARENT_PHONE,
                Device.revoked_at.is_(None),
            )
            .values(revoked_at=now, push_token=None)
        )
    key = new_device_key()
    device = Device(
        home_id=code.home_id,
        kind=body.kind,
        name=body.name,
        room=body.room,
        key_hash=hash_token(key),
    )
    db.add(device)
    await db.flush()
    await announce(db, device.home_id, Topic.DEVICES)
    return Linked(device_id=device.id, device_key=key)


@router.get("/me")
async def get_my_home(device: CurrentDevice, db: Db) -> DeviceHome:
    home = (await db.scalars(select(Home).where(Home.id == device.home_id))).one()
    contacts: list[Contact] = []
    if device.kind is DeviceKind.PARENT_PHONE:
        rows = await db.execute(
            select(User.name, User.phone)
            .join(HomeMember, HomeMember.user_id == User.id)
            .where(HomeMember.home_id == home.id)
            .order_by(HomeMember.alert_order)
        )
        contacts = [Contact(name=name, phone=phone) for name, phone in rows]
    return DeviceHome(
        device_id=device.id,
        kind=device.kind,
        paused=device.paused,
        parent_name=home.parent_name,
        parent_gender=home.parent_gender,
        timezone=home.timezone,
        caregivers=contacts,
    )
