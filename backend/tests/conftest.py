import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url

from raaey_api.config import Environment, Settings
from raaey_api.firebase import Firebase
from raaey_api.main import create_app
from raaey_api.models import Base
from tests.helpers import PROJECT, FakeGoogleKeys

# Nothing listens on port 1, so this database is always unreachable.
NO_DATABASE = "postgresql+psycopg://raaey:secret-pw@127.0.0.1:1/raaey"


def make_settings(url: str = NO_DATABASE, **values: object) -> Settings:
    defaults: dict[str, object] = {
        "environment": Environment.TEST,
        "database_url": SecretStr(url),
        "cors_origins": ["https://app.example.com"],
        "secret_key": SecretStr("test-only-" * 5),
        "firebase_project_id": "raaey-test",
    }
    return Settings(_env_file=None, **(defaults | values))  # type: ignore[arg-type]


@pytest.fixture
def app() -> FastAPI:
    return create_app(make_settings())


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    return url


def alembic_config(url: str) -> Config:
    config = Config(Path(__file__).parents[1] / "alembic.ini")
    config.attributes["url"] = url
    return config


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    # These tests delete everything, so never run them on a normal database.
    assert (make_url(database_url).database or "").endswith("_test")
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(database_url), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def keys() -> FakeGoogleKeys:
    return FakeGoogleKeys()


@pytest.fixture
def api(engine: Engine, database_url: str, keys: FakeGoogleKeys) -> Iterator[TestClient]:
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {', '.join(Base.metadata.tables)} CASCADE"))
    with TestClient(create_app(make_settings(database_url), Firebase(PROJECT, keys))) as client:
        yield client
