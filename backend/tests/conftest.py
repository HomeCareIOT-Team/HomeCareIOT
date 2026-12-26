import os
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from raaey_api.config import Environment, Settings
from raaey_api.main import create_app

# Nothing listens on port 1, so this database is always unreachable.
NO_DATABASE = "postgresql+psycopg://raaey:secret-pw@127.0.0.1:1/raaey"


def make_settings(url: str = NO_DATABASE, **values: object) -> Settings:
    defaults: dict[str, object] = {
        "environment": Environment.TEST,
        "database_url": SecretStr(url),
        "cors_origins": ["https://app.example.com"],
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
