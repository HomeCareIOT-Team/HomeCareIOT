import pytest
from pydantic import ValidationError

from raaey_api.config import Environment
from tests.conftest import make_settings

GOOD_URL = "postgresql+psycopg://raaey:long-random-pw@db/raaey"


def test_password_is_hidden_when_settings_are_printed() -> None:
    assert "secret-pw" not in repr(make_settings())


@pytest.mark.parametrize("url", ["not a url", "sqlite:///x.db", "postgresql://raaey:pw@db/raaey"])
def test_wrong_database_address_is_refused_without_showing_it(url: str) -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(url)
    assert url not in str(error.value)


@pytest.mark.parametrize(
    ("url", "origins"),
    [
        ("postgresql+psycopg://raaey:change-me@db/raaey", []),
        ("postgresql+psycopg://raaey@db/raaey", []),
        (GOOD_URL, ["*"]),
        (GOOD_URL, ["http://app.example.com"]),
    ],
)
def test_production_refuses_unsafe_settings(url: str, origins: list[str]) -> None:
    with pytest.raises(ValidationError):
        make_settings(url, environment=Environment.PRODUCTION, cors_origins=origins)


def test_production_accepts_safe_settings() -> None:
    settings = make_settings(GOOD_URL, environment=Environment.PRODUCTION)
    assert settings.is_production
