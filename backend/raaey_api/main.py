"""Builds the API. Run it with: uvicorn raaey_api.main:create_app --factory"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from raaey_api.api import auth, devices, health, homes
from raaey_api.config import Settings, get_settings
from raaey_api.database import Database
from raaey_api.errors import install_error_handlers
from raaey_api.firebase import Firebase
from raaey_api.limits import Limiter
from raaey_api.logs import configure_logging
from raaey_api.middleware import HEADER, RequestContextMiddleware
from raaey_api.security import Secrets


def create_app(settings: Settings | None = None, firebase: Firebase | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    database = Database(settings.database_url.get_secret_value())

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await database.close()

    app = FastAPI(
        title="Raaey API",
        version="0.1.0",
        lifespan=lifespan,
        # The API page helps developers; in production it would help attackers.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    secrets = Secrets(settings.secret_key.get_secret_value())
    app.state.database = database
    app.state.secrets = secrets
    app.state.firebase = firebase or Firebase(settings.firebase_project_id)
    app.state.limiter = Limiter(database, secrets)
    install_error_handlers(app)
    for router in (health.router, auth.router, homes.router, devices.router):
        app.include_router(router)
    # The last one added runs first: every response gets an ID, even a refusal.
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", HEADER],
            expose_headers=[HEADER],
        )
    app.add_middleware(RequestContextMiddleware)
    return app
