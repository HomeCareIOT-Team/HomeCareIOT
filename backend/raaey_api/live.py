"""Tells connected phones that something changed, the moment it is saved.

A change is announced through PostgreSQL inside the transaction that makes it.
So it is sent only if the change is really saved, and it reaches phones
connected to any copy of the server.

Phones are told only *what* changed, never the details. They then ask for the
current state, so a lost or repeated message can't leave them with wrong data.
"""

import asyncio
import json
import logging
from collections.abc import Iterable
from enum import StrEnum
from uuid import UUID

import psycopg
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

CHANNEL = "raaey_changes"


class Topic(StrEnum):
    ALERTS = "alerts"
    DEVICES = "devices"
    HOME = "home"
    ROUTINE = "routine"


Change = tuple[UUID, Topic]


async def announce(db: AsyncSession, home_id: UUID, topic: Topic) -> None:
    payload = json.dumps({"home_id": str(home_id), "topic": topic})
    await db.execute(select(func.pg_notify(CHANNEL, payload)))


class Subscription:
    """The changes one connected phone has not been told about yet."""

    def __init__(self, homes: Iterable[UUID]) -> None:
        self.homes = set(homes)
        self._changes: set[Change] = set()
        self._ready = asyncio.Event()

    def add(self, change: Change) -> None:
        if change[0] in self.homes:
            self._changes.add(change)
            self._ready.set()

    def add_everything(self) -> None:
        for home_id in self.homes:
            for topic in Topic:
                self.add((home_id, topic))

    async def next(self) -> list[Change]:
        await self._ready.wait()
        self._ready.clear()
        changes, self._changes = self._changes, set()
        return sorted(changes)


class Live:
    def __init__(self, database_url: str) -> None:
        url = make_url(database_url).set(drivername="postgresql")
        self._address = url.render_as_string(hide_password=False)
        self._subscriptions: set[Subscription] = set()

    def subscribe(self, homes: Iterable[UUID]) -> Subscription:
        subscription = Subscription(homes)
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    async def run(self) -> None:
        """Listens for as long as the server runs, and reconnects by itself."""
        while True:
            try:
                await self._listen()
            except (psycopg.Error, OSError) as error:
                logger.warning("Live updates lost the database: %s", type(error).__name__)
            except Exception:
                logger.exception("Live updates stopped, starting them again")
            await asyncio.sleep(1)

    async def _listen(self) -> None:
        connection = await psycopg.AsyncConnection.connect(
            self._address, autocommit=True, connect_timeout=3
        )
        async with connection:
            await connection.execute(f"LISTEN {CHANNEL}")
            # Anything could have changed while nobody was listening.
            for subscription in self._subscriptions:
                subscription.add_everything()
            while True:
                async for notice in connection.notifies(timeout=15):
                    self._deliver(notice.payload)
                # Quiet for a while: make sure the connection is still alive.
                async with asyncio.timeout(5):
                    await connection.execute("SELECT 1")

    def _deliver(self, payload: str) -> None:
        message = json.loads(payload)
        change = (UUID(message["home_id"]), Topic(message["topic"]))
        for subscription in self._subscriptions:
            subscription.add(change)
