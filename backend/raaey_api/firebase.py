"""Checks the proof Firebase gives a phone after a correct SMS code.

Follows https://firebase.google.com/docs/auth/admin/verify-id-tokens
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

import jwt

from raaey_api.errors import ApiError

logger = logging.getLogger(__name__)

KEYS_URL = (
    "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
)
# The app sends the proof straight after the code, so an old one is suspicious.
MAX_AGE = timedelta(minutes=10)
CLOCK_SKEW = timedelta(seconds=30)


@dataclass(frozen=True)
class PhoneProof:
    uid: str
    phone: str


class KeySource(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK: ...


class Firebase:
    def __init__(self, project_id: str | None, keys: KeySource | None = None) -> None:
        self._project_id = project_id
        self._keys = keys or jwt.PyJWKClient(KEYS_URL, lifespan=3600, timeout=5)

    async def verify(self, token: str) -> PhoneProof:
        if self._project_id is None:
            raise ApiError(503, "sign_in_unavailable", "FIREBASE_PROJECT_ID is not set")
        try:
            # Fetching Google's keys blocks, so it gets its own thread.
            key = await asyncio.to_thread(self._keys.get_signing_key_from_jwt, token)
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self._project_id,
                issuer=f"https://securetoken.google.com/{self._project_id}",
                leeway=CLOCK_SKEW,
                options={"require": ["exp", "iat", "aud", "iss", "sub", "auth_time"]},
            )
        except jwt.PyJWKClientConnectionError:
            logger.warning("Could not fetch Google's signing keys")
            raise ApiError(503, "sign_in_unavailable", "Could not reach Google") from None
        except (jwt.PyJWTError, ValueError):
            raise _refused() from None

        uid, phone = claims["sub"], claims.get("phone_number")
        method = (claims.get("firebase") or {}).get("sign_in_provider")
        if not (isinstance(uid, str) and 0 < len(uid) <= 128 and isinstance(phone, str)):
            raise _refused()
        # Only a number confirmed by SMS counts, not another way of signing in.
        if method != "phone":
            raise _refused()
        try:
            age = datetime.now(UTC) - datetime.fromtimestamp(claims["auth_time"], UTC)
        except (TypeError, ValueError, OverflowError, OSError):
            raise _refused() from None
        if not -CLOCK_SKEW <= age <= MAX_AGE:
            raise _refused()
        return PhoneProof(uid=uid, phone=phone)


def _refused() -> ApiError:
    return ApiError(401, "invalid_proof", "The Firebase token is not valid or is too old")
