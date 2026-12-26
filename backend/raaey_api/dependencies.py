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
from raaey_api.models import Device, Home, HomeMember, Session, User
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


async def _caregiver(credentials: Credentials, db: Db, secrets: SecretsDep) -> Caregiver:
    session_id = secrets.session_id(credentials.credentials) if credentials else None
    if session_id is None:
        raise not_signed_in()
    # Looked up every time, so signing out works at once.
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
    if row is None:
        raise not_signed_in()
    return Caregiver(user=row[0], session=row[1])


CurrentCaregiver = Annotated[Caregiver, Depends(_caregiver)]


async def _device(credentials: Credentials, db: Db) -> Device:
    key = credentials.credentials if credentials else ""
    if not key.startswith(DEVICE_KEY_PREFIX):
        raise not_signed_in()
    device = await db.scalar(
        select(Device).where(Device.key_hash == hash_token(key), Device.revoked_at.is_(None))
    )
    if device is None:
        raise ApiError(401, "device_unlinked", "This device is not linked to a home")
    now = datetime.now(UTC)
    if device.last_seen_at is None or now - device.last_seen_at > timedelta(seconds=30):
        await db.execute(update(Device).where(Device.id == device.id).values(last_seen_at=now))
    return device


CurrentDevice = Annotated[Device, Depends(_device)]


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
