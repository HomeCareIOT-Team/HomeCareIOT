"""Who is calling, and what they may touch."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from raaey_api.errors import ApiError
from raaey_api.firebase import Firebase
from raaey_api.limits import Limiter
from raaey_api.live import Topic, announce
from raaey_api.models import Device, DeviceKind, Home, HomeMember, Session, User
from raaey_api.security import DEVICE_KEY_PREFIX, Secrets, hash_token


async def _db(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.database.session.begin() as db:
        yield db


# "function": save before answering, so an app never hears "done" too early.
Db = Annotated[AsyncSession, Depends(_db, scope="function")]


def _secrets(request: Request) -> Secrets:
    secrets: Secrets = request.app.state.secrets
    return secrets


def _firebase(request: Request) -> Firebase:
    firebase: Firebase = request.app.state.firebase
    return firebase


def _limiter(request: Request) -> Limiter:
    limiter: Limiter = request.app.state.limiter
    return limiter


def _client_address(request: Request) -> str:
    return request.client.host if request.client else "unknown"


SecretsDep = Annotated[Secrets, Depends(_secrets)]
FirebaseDep = Annotated[Firebase, Depends(_firebase)]
LimiterDep = Annotated[Limiter, Depends(_limiter)]
ClientAddress = Annotated[str, Depends(_client_address)]

_bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def not_signed_in() -> ApiError:
    return ApiError(401, "not_signed_in", "Sign in again", {"WWW-Authenticate": "Bearer"})


@dataclass(frozen=True)
class Caregiver:
    user: User
    session: Session


async def find_caregiver(db: AsyncSession, session_id: UUID) -> Caregiver | None:
    row = (
        await db.execute(
            select(User, Session)
            .join(Session, Session.user_id == User.id)
            .where(
                Session.id == session_id,
                Session.revoked_at.is_(None),
                Session.expires_at > datetime.now(UTC),
            )
        )
    ).one_or_none()
    return Caregiver(user=row[0], session=row[1]) if row else None


async def _caregiver(credentials: Credentials, db: Db, secrets: SecretsDep) -> Caregiver:
    session_id = secrets.session_id(credentials.credentials) if credentials else None
    # Looked up every time, so signing out works at once.
    caregiver = await find_caregiver(db, session_id) if session_id else None
    if caregiver is None:
        raise not_signed_in()
    return caregiver


CurrentCaregiver = Annotated[Caregiver, Depends(_caregiver)]


async def find_device(db: AsyncSession, key: str) -> Device | None:
    """The linked device with this key. Also notes that it was just seen."""
    device = await db.scalar(
        select(Device).where(Device.key_hash == hash_token(key), Device.revoked_at.is_(None))
    )
    if device is None:
        return None
    now = datetime.now(UTC)
    last_seen = device.last_seen_at
    if last_seen is None or now - last_seen > timedelta(seconds=30):
        await db.execute(update(Device).where(Device.id == device.id).values(last_seen_at=now))
    if last_seen is None:
        # Only now is the phone or camera really connected.
        await announce(db, device.home_id, Topic.DEVICES)
    return device


async def _device(credentials: Credentials, db: Db) -> Device:
    key = credentials.credentials if credentials else ""
    if not key.startswith(DEVICE_KEY_PREFIX):
        raise not_signed_in()
    device = await find_device(db, key)
    if device is None:
        raise ApiError(401, "device_unlinked", "This device is not linked to a home")
    return device


CurrentDevice = Annotated[Device, Depends(_device)]


async def _parent_phone(device: CurrentDevice) -> Device:
    if device.kind is not DeviceKind.PARENT_PHONE:
        raise ApiError(403, "not_allowed", "Only the parent's phone can do this")
    return device


ParentPhone = Annotated[Device, Depends(_parent_phone)]


async def _member_home(home_id: UUID, caregiver: CurrentCaregiver, db: Db) -> Home:
    home = await db.scalar(
        select(Home)
        .join(HomeMember, HomeMember.home_id == Home.id)
        .where(Home.id == home_id, HomeMember.user_id == caregiver.user.id)
    )
    # The same answer for "not yours" and "doesn't exist".
    if home is None:
        raise ApiError(404, "not_found", "Home not found")
    return home


MemberHome = Annotated[Home, Depends(_member_home)]
