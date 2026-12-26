"""The PostgreSQL connection shared by the whole API."""

import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, url: str) -> None:
        self._engine = create_async_engine(
            url, pool_pre_ping=True, hide_parameters=True, connect_args={"connect_timeout": 3}
        )
        self.session: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self._engine, expire_on_commit=False
        )

    async def is_ready(self) -> bool:
        try:
            async with asyncio.timeout(4), self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except (SQLAlchemyError, OSError, TimeoutError) as error:
            # Only the type: the full message can name the server and user.
            logger.warning("Database is not reachable: %s", type(error).__name__)
            return False
        return True

    async def close(self) -> None:
        await self._engine.dispose()
