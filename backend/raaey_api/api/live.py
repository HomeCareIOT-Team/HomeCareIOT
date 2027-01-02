"""The live connection that both apps keep open while they are on screen.

1. Connect to /live and send {"token": "<access token or device key>"}.
2. The server answers {"type": "ready"}. Load everything now.
3. {"type": "changed", "home_id": "...", "topic": "alerts"} means: load that
   again. Topics are alerts, devices, home and routine.
4. {"type": "ping"} arrives every 20 seconds. After 60 seconds of silence,
   connect again.

Close codes: 4401 means the token no longer works, so refresh or link again.
"""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from raaey_api.database import Database
from raaey_api.dependencies import find_caregiver, find_device
from raaey_api.live import Live, Subscription
from raaey_api.models import HomeMember
from raaey_api.security import DEVICE_KEY_PREFIX, Secrets

router = APIRouter()

NOT_SIGNED_IN = 4401
HELLO_TIMEOUT = 10
PING_EVERY = 20


class Hello(BaseModel):
    token: str = Field(min_length=1, max_length=4096)


# Looks up which homes the phone may hear about; None once it is signed out.
FindHomes = Callable[[], Awaitable[set[UUID] | None]]


def _finder(token: str, database: Database, secrets: Secrets) -> FindHomes:
    # The access token itself lasts 15 minutes, but the connection may stay
    # open for as long as the session behind it is valid.
    session_id = None if token.startswith(DEVICE_KEY_PREFIX) else secrets.session_id(token)

    async def find() -> set[UUID] | None:
        async with database.session.begin() as db:
            if token.startswith(DEVICE_KEY_PREFIX):
                device = await find_device(db, token)
                return {device.home_id} if device else None
            caregiver = await find_caregiver(db, session_id) if session_id else None
            if caregiver is None:
                return None
            homes = await db.scalars(
                select(HomeMember.home_id).where(HomeMember.user_id == caregiver.user.id)
            )
            return set(homes)

    return find


async def _send_changes(
    socket: WebSocket, subscription: Subscription, find_homes: FindHomes
) -> None:
    while True:
        try:
            async with asyncio.timeout(PING_EVERY):
                changes = await subscription.next()
        except TimeoutError:
            changes = []
        # Checked before anything is sent, so a signed-out phone hears nothing.
        homes = await find_homes()
        if homes is None:
            await socket.close(NOT_SIGNED_IN)
            return
        subscription.homes = homes
        for home_id, topic in changes:
            if home_id in homes:
                await socket.send_json({"type": "changed", "home_id": str(home_id), "topic": topic})
        if not changes:
            await socket.send_json({"type": "ping"})


async def _wait_until_closed(socket: WebSocket) -> None:
    while True:
        await socket.receive_text()


@router.websocket("/live")
async def live(socket: WebSocket) -> None:
    state = socket.app.state
    hub: Live = state.live
    await socket.accept()
    try:
        async with asyncio.timeout(HELLO_TIMEOUT):
            hello = Hello.model_validate_json(await socket.receive_text())
    except (TimeoutError, ValidationError, KeyError):
        await socket.close(NOT_SIGNED_IN)
        return
    except WebSocketDisconnect:
        return

    find_homes = _finder(hello.token, state.database, state.secrets)
    homes = await find_homes()
    if homes is None:
        await socket.close(NOT_SIGNED_IN)
        return

    # Subscribe before saying "ready", so nothing is missed in between.
    subscription = hub.subscribe(homes)
    tasks = [
        asyncio.create_task(_send_changes(socket, subscription, find_homes)),
        asyncio.create_task(_wait_until_closed(socket)),
    ]
    try:
        await socket.send_json({"type": "ready"})
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for error in [task.exception() for task in done]:
            if error is not None:
                raise error
    except (WebSocketDisconnect, KeyError, RuntimeError):
        pass  # the phone went away
    finally:
        hub.unsubscribe(subscription)
        # Not waited for: this may itself be running because of a cancellation.
        for task in tasks:
            task.cancel()
