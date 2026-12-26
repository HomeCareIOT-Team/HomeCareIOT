"""Caregiver sign-in, staying signed in, and signing out."""

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from raaey_api.dependencies import (
    ClientAddress,
    CurrentCaregiver,
    Db,
    FirebaseDep,
    LimiterDep,
    SecretsDep,
    not_signed_in,
)
from raaey_api.errors import ApiError
from raaey_api.firebase import PhoneProof
from raaey_api.models import Home, HomeMember, Session, User
from raaey_api.security import ACCESS_LIFETIME, hash_token, new_token

router = APIRouter(prefix="/auth", tags=["sign-in"])

# Counted from the last use, so an app in regular use stays signed in.
SESSION_LIFETIME = timedelta(days=60)
# If the answer to a refresh is lost, the app may repeat it for this long.
REFRESH_GRACE = timedelta(seconds=60)


class SignInRequest(BaseModel):
    firebase_token: Annotated[str, Field(min_length=1, max_length=4096)]


class RefreshRequest(BaseModel):
    refresh_token: Annotated[str, Field(min_length=1, max_length=256)]


class Tokens(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: Annotated[int, Field(description="Seconds until access_token stops working")]


async def _find_or_create_user(db: AsyncSession, proof: PhoneProof) -> User:
    try:
        async with db.begin_nested():
            created = await db.scalar(
                insert(User)
                .values(id=uuid4(), firebase_uid=proof.uid, phone=proof.phone)
                .on_conflict_do_nothing(index_elements=[User.firebase_uid])
                .returning(User.id)
            )
            user = (await db.scalars(select(User).where(User.firebase_uid == proof.uid))).one()
            if user.phone != proof.phone:
                user.phone = proof.phone
                await db.flush()
    except IntegrityError:
        # Numbers get reused by phone companies. The new owner must never land
        # in the previous owner's account, so a person has to sort this out.
        raise ApiError(409, "phone_in_use", "Another account uses this number") from None
    if created:
        home = Home()
        db.add(home)
        await db.flush()
        db.add(HomeMember(home_id=home.id, user_id=user.id, alert_order=1))
    return user


@router.post("/sign-in")
async def sign_in(
    body: SignInRequest,
    db: Db,
    firebase: FirebaseDep,
    secrets: SecretsDep,
    limiter: LimiterDep,
    address: ClientAddress,
) -> Tokens:
    """Trade the proof from Firebase for Raaey's own tokens.

    The first sign-in also creates the account and its home.
    """
    await limiter.hit("sign-in", address, limit=30, period=timedelta(minutes=10))
    proof = await firebase.verify(body.firebase_token)
    user = await _find_or_create_user(db, proof)
    refresh_token = new_token()
    session = Session(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.now(UTC) + SESSION_LIFETIME,
    )
    db.add(session)
    await db.flush()
    return Tokens(
        access_token=secrets.access_token(session.id),
        refresh_token=refresh_token,
        expires_in=int(ACCESS_LIFETIME.total_seconds()),
    )


@router.post("/refresh")
async def refresh(
    body: RefreshRequest, db: Db, secrets: SecretsDep, limiter: LimiterDep, address: ClientAddress
) -> Tokens:
    """Get new tokens. The old refresh token stops working."""
    await limiter.hit("refresh", address, limit=120, period=timedelta(minutes=10))
    given = hash_token(body.refresh_token)
    now = datetime.now(UTC)
    session = await db.scalar(
        select(Session)
        .where(or_(Session.token_hash == given, Session.previous_token_hash == given))
        .with_for_update()
    )
    if session is None or session.revoked_at is not None or session.expires_at <= now:
        raise not_signed_in()
    if session.token_hash != given and (
        session.rotated_at is None or now - session.rotated_at > REFRESH_GRACE
    ):
        # An old token used again means somebody copied it. End the session
        # for both, and save that before refusing.
        session.revoked_at = now
        await db.commit()
        raise not_signed_in()

    refresh_token = new_token()
    session.token_hash = hash_token(refresh_token)
    session.previous_token_hash = given
    session.rotated_at = now
    session.expires_at = now + SESSION_LIFETIME
    return Tokens(
        access_token=secrets.access_token(session.id),
        refresh_token=refresh_token,
        expires_in=int(ACCESS_LIFETIME.total_seconds()),
    )


@router.post("/sign-out", status_code=204)
async def sign_out(caregiver: CurrentCaregiver) -> None:
    """End this phone's session. Other phones stay signed in."""
    caregiver.session.revoked_at = datetime.now(UTC)
    caregiver.session.push_token = None
