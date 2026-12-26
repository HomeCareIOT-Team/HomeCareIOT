"""Lets the server and monitoring tools check that Raaey is up."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from raaey_api.database import Database
from raaey_api.errors import ApiError

router = APIRouter(prefix="/health", tags=["health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


@router.get("/live")
async def live() -> Health:
    """The API process is running."""
    return Health()


@router.get("/ready")
async def ready(request: Request) -> Health:
    """The API can reach its database, so it can serve the apps."""
    database: Database = request.app.state.database
    if not await database.is_ready():
        raise ApiError(503, "not_ready", "The database is not reachable")
    return Health()
