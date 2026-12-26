import json
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from raaey_api.config import Environment
from raaey_api.logs import JsonFormatter
from raaey_api.main import create_app
from tests.conftest import make_settings


def test_live_works_without_a_database(client: TestClient) -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_a_missing_database(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "not_ready"
    assert "secret-pw" not in response.text + caplog.text


@pytest.mark.database
def test_ready_with_a_real_database(database_url: str) -> None:
    with TestClient(create_app(make_settings(database_url))) as client:
        assert client.get("/health/ready").status_code == 200


def test_unknown_page_uses_the_common_error_shape(client: TestClient) -> None:
    response = client.get("/nope")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_wrong_method_keeps_the_allow_header(client: TestClient) -> None:
    response = client.post("/health/live")
    assert response.status_code == 405
    assert response.headers["Allow"] == "GET"


def test_invalid_request_never_repeats_what_was_sent(app: FastAPI) -> None:
    class Body(BaseModel):
        code: int

    @app.post("/echo")
    async def echo(body: Body) -> None: ...

    response = TestClient(app).post("/echo", json={"code": "private-value"})
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == [{"field": "body.code", "problem": "int_parsing"}]
    assert "private-value" not in response.text


def test_crash_is_logged_but_not_shown(app: FastAPI, caplog: pytest.LogCaptureFixture) -> None:
    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("internal detail")

    response = TestClient(app).get("/crash")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "internal detail" not in response.text
    assert "internal detail" in caplog.text


def test_request_id_is_kept_only_when_safe(client: TestClient) -> None:
    kept = client.get("/health/live", headers={"X-Request-ID": "phone-12345"})
    assert kept.headers["X-Request-ID"] == "phone-12345"
    replaced = client.get("/health/live", headers={"X-Request-ID": "bad id {}"})
    assert replaced.headers["X-Request-ID"] != "bad id {}"


def test_query_string_is_not_logged(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="raaey_api"):
        client.get("/health/live?token=private-token")
    record = next(r for r in caplog.records if r.name == "raaey_api.request")
    line = JsonFormatter().format(record)
    assert json.loads(line)["path"] == "/health/live"
    assert "private-token" not in line


def test_only_listed_websites_are_allowed(client: TestClient) -> None:
    def allowed(origin: str) -> str | None:
        response = client.get("/health/live", headers={"Origin": origin})
        header: str | None = response.headers.get("Access-Control-Allow-Origin")
        return header

    assert allowed("https://app.example.com") == "https://app.example.com"
    assert allowed("https://evil.example.com") is None


def test_api_page_is_hidden_in_production(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    production = TestClient(create_app(make_settings(environment=Environment.PRODUCTION)))
    assert production.get("/docs").status_code == 404
    assert production.get("/openapi.json").status_code == 404
