"""Tokens, keys and codes. Only hashes of them ever reach the database."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

ACCESS_LIFETIME = timedelta(minutes=15)
DEVICE_KEY_PREFIX = "rdk_"

_ALGORITHM = "HS256"
_AUDIENCE = "raaey-api"


def new_token() -> str:
    return secrets.token_urlsafe(32)


def new_device_key() -> str:
    return DEVICE_KEY_PREFIX + new_token()


def new_link_code() -> str:
    return f"{secrets.randbelow(1_000_000):06}"


def hash_token(token: str) -> str:
    """For long random tokens, which can't be guessed from their hash."""
    return hashlib.sha256(token.encode()).hexdigest()


class Secrets:
    """Everything that depends on SECRET_KEY."""

    def __init__(self, secret_key: str) -> None:
        self._key = secret_key.encode()

    def keyed_hash(self, purpose: str, value: str) -> str:
        """For short values, which could be guessed from a plain hash."""
        message = f"{purpose}\0{value}".encode()
        return hmac.new(self._key, message, hashlib.sha256).hexdigest()

    @property
    def _access_key(self) -> str:
        return self.keyed_hash("key", "access-token")

    def access_token(self, session_id: UUID) -> str:
        now = datetime.now(UTC)
        claims = {
            "sub": str(session_id),
            "aud": _AUDIENCE,
            "iat": now,
            "exp": now + ACCESS_LIFETIME,
        }
        return jwt.encode(claims, self._access_key, _ALGORITHM)

    def session_id(self, access_token: str) -> UUID | None:
        """The session this token belongs to, or None if it isn't valid."""
        try:
            claims = jwt.decode(
                access_token,
                self._access_key,
                algorithms=[_ALGORITHM],
                audience=_AUDIENCE,
                options={"require": ["sub", "aud", "iat", "exp"]},
            )
            return UUID(claims["sub"])
        except (jwt.InvalidTokenError, ValueError):
            return None
