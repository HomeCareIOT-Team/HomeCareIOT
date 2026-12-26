"""Slows down guessing. Counts are kept in the database, so a restart or a
second server doesn't reset them."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from raaey_api.database import Database
from raaey_api.errors import ApiError
from raaey_api.models import RateLimit
from raaey_api.security import Secrets


class Limiter:
    def __init__(self, database: Database, secrets: Secrets) -> None:
        self._database = database
        self._secrets = secrets

    async def hit(self, action: str, who: str, limit: int, period: timedelta) -> None:
        """Counts one try, and refuses it if there were too many.

        Saved separately, so a try counts even when the request then fails. Call
        it before using the request's own database session, or one request holds
        two connections.
        """
        async with self._database.session.begin() as db:
            count, wait = await self._count(db, action, who, period)
        self._check(count, limit, wait)

    async def hit_within(
        self, db: AsyncSession, action: str, who: str, limit: int, period: timedelta
    ) -> None:
        """Like hit, but only counts requests that succeed."""
        count, wait = await self._count(db, action, who, period)
        self._check(count, limit, wait)

    async def _count(
        self, db: AsyncSession, action: str, who: str, period: timedelta
    ) -> tuple[int, int]:
        now = datetime.now(UTC)
        seconds = int(period.total_seconds())
        window = int(now.timestamp()) // seconds + 1
        ends_at = datetime.fromtimestamp(window * seconds, UTC)
        await db.execute(delete(RateLimit).where(RateLimit.window_ends_at < now))
        key_hash = self._secrets.keyed_hash("limit", f"{action}\0{who}")
        count = await db.scalar(
            insert(RateLimit)
            .values(key_hash=key_hash, window_ends_at=ends_at)
            .on_conflict_do_update(
                index_elements=[RateLimit.key_hash, RateLimit.window_ends_at],
                set_={"count": RateLimit.count + 1},
            )
            .returning(RateLimit.count)
        )
        return count or 1, max(1, int((ends_at - now).total_seconds()))

    @staticmethod
    def _check(count: int, limit: int, wait: int) -> None:
        if count > limit:
            raise ApiError(
                429, "too_many_tries", "Too many tries. Wait a while", {"Retry-After": str(wait)}
            )
