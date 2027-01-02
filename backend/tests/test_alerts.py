"""Asking for help, end to end, including when things go wrong."""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from starlette.testclient import WebSocketTestSession
from starlette.websockets import WebSocketDisconnect

from raaey_api.api import live as live_api
from tests.helpers import Caregiver, auth, link

pytestmark = pytest.mark.database


def ago(**time_back: float) -> str:
    return (datetime.now(UTC) - timedelta(**time_back)).isoformat()


class Home:
    """Ahmed's phone, Mom's phone and a camera, all linked."""

    def __init__(self, api: TestClient, phone: str = "+201012345678") -> None:
        self.api = api
        self.ahmed = Caregiver(api, phone)
        api.patch("/me", json={"name": "Ahmed"}, headers=self.ahmed.headers)
        self.mom = link(api, self.ahmed.code()).json()["device_key"]
        self.camera = link(api, self.ahmed.code("camera"), "camera").json()["device_key"]
        self.url = f"/homes/{self.ahmed.home}"

    def raise_alert(self, kind: str = "help", **changes: Any) -> httpx2.Response:
        body = {"event_id": str(uuid4()), "kind": kind, "occurred_at": ago(seconds=1)} | changes
        key = self.mom if kind == "help" else self.camera
        return self.api.post("/device/alerts", json=body, headers=auth(key))

    def alerts(self, **params: Any) -> list[dict[str, Any]]:
        response = self.api.get(f"{self.url}/alerts", params=params, headers=self.ahmed.headers)
        alerts: list[dict[str, Any]] = response.json()
        return alerts

    def answer(self, alert_id: str, how: str, **body: str) -> httpx2.Response:
        url = f"{self.url}/alerts/{alert_id}/{how}"
        return self.api.post(url, json=body or None, headers=self.ahmed.headers)

    def timeline(self) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = self.api.get(
            f"{self.url}/events", headers=self.ahmed.headers
        ).json()
        return events


@pytest.fixture
def home(api: TestClient) -> Home:
    return Home(api)


@contextmanager
def connected(api: TestClient, token: str) -> Iterator[WebSocketTestSession]:
    with api.websocket_connect("/live") as socket:
        socket.send_json({"token": token})
        assert socket.receive_json() == {"type": "ready"}
        yield socket


def next_change(socket: WebSocketTestSession) -> dict[str, Any]:
    while True:
        message: dict[str, Any] = socket.receive_json()
        if message["type"] != "ping":
            return message


# ------------------------------------------------------------ asking for help


def test_help_from_start_to_finish(home: Home) -> None:
    raised = home.raise_alert()
    assert raised.status_code == 201
    alert_id = raised.json()["id"]
    [alert] = home.alerts(active=True)
    assert (alert["id"], alert["kind"], alert["status"]) == (alert_id, "help", "open")

    assert home.answer(alert_id, "acknowledge").json()["acknowledged_by"] == "Ahmed"
    [for_mom] = home.api.get("/device/alerts", headers=auth(home.mom)).json()
    assert for_mom["acknowledged_by"] == "Ahmed"

    assert home.answer(alert_id, "resolve", resolution="handled").json()["status"] == "resolved"
    assert home.alerts(active=True) == []
    assert home.api.get("/device/alerts", headers=auth(home.mom)).json() == []
    assert len(home.alerts()) == 1


def test_a_retry_after_a_lost_answer_is_the_same_alert(home: Home) -> None:
    event_id = str(uuid4())
    first = home.raise_alert(event_id=event_id)
    again = home.raise_alert(event_id=event_id)
    assert (first.status_code, again.status_code) == (201, 200)
    assert first.json()["id"] == again.json()["id"]

    # Even when it arrives after the alert was already closed.
    home.answer(first.json()["id"], "resolve", resolution="handled")
    late = home.raise_alert(event_id=event_id)
    assert late.json()["id"] == first.json()["id"]
    assert len(home.alerts()) == 1


def test_pressing_many_times_always_works_and_makes_one_alert(home: Home) -> None:
    with ThreadPoolExecutor(10) as pool:
        answers = list(pool.map(lambda _: home.raise_alert(), range(60)))
    assert {answer.status_code for answer in answers} <= {200, 201}
    assert len(home.alerts()) == 1
    assert [event["kind"] for event in home.timeline()] == ["asked_help"]


def test_two_presses_at_the_same_moment_make_one_alert(home: Home, engine: Engine) -> None:
    # Noting that a phone was just seen would queue the presses by accident.
    home.api.get("/device/alerts", headers=auth(home.mom))
    with ThreadPoolExecutor(2) as pool:
        # Hold both back until they are waiting, then let them go together.
        with engine.begin() as db:
            db.execute(text("SELECT id FROM homes FOR UPDATE"))
            presses = [pool.submit(home.raise_alert) for _ in range(2)]
            time.sleep(0.4)
            assert not any(press.done() for press in presses)
        assert sorted(press.result().status_code for press in presses) == [200, 201]
    assert len(home.alerts()) == 1


def test_asking_again_after_an_answer_is_a_new_alert(home: Home) -> None:
    home.answer(home.raise_alert().json()["id"], "acknowledge")
    assert home.raise_alert().status_code == 201
    assert len(home.alerts(active=True)) == 2


def test_an_old_unanswered_fall_does_not_hide_a_new_one(home: Home) -> None:
    home.raise_alert("fall", occurred_at=ago(hours=6))
    assert home.raise_alert("fall", occurred_at=ago(hours=6, minutes=5)).status_code == 200
    assert home.raise_alert("fall").status_code == 201
    assert len(home.alerts(active=True)) == 2


def test_help_and_a_fall_are_separate(home: Home) -> None:
    home.raise_alert("fall", score=0.7, model_version="4-forest")
    home.raise_alert("help")
    assert {alert["kind"] for alert in home.alerts()} == {"fall", "help"}


@pytest.mark.parametrize(
    "clock", ["1970-01-01T00:00:00Z", "0001-01-01T00:00:00Z", "2099-01-01T00:00:00Z"]
)
def test_a_wrong_device_clock_does_not_matter(home: Home, clock: str) -> None:
    alert = home.raise_alert("fall", occurred_at=clock).json()
    age = datetime.now(UTC) - datetime.fromisoformat(alert["occurred_at"])
    assert abs(age) < timedelta(seconds=30)


def test_a_fall_sent_late_keeps_its_real_time(home: Home) -> None:
    when = ago(hours=3)
    alert = home.raise_alert("fall", occurred_at=when).json()
    assert datetime.fromisoformat(alert["occurred_at"]) == datetime.fromisoformat(when)


def test_each_device_raises_only_its_own_kind(home: Home) -> None:
    body = {"event_id": str(uuid4()), "occurred_at": ago(seconds=1)}
    for key, kind in ((home.mom, "fall"), (home.camera, "help")):
        response = home.api.post("/device/alerts", json=body | {"kind": kind}, headers=auth(key))
        assert response.status_code == 403
    assert home.api.get("/device/alerts", headers=auth(home.camera)).status_code == 403


@pytest.mark.parametrize(
    "changes",
    [{"score": 2}, {"kind": "gas"}, {"occurred_at": "2026-12-26T10:00:00"}, {"event_id": "1"}],
    ids=str,
)
def test_bad_alerts_are_refused(home: Home, changes: dict[str, Any]) -> None:
    kind = changes.pop("kind", "fall")
    assert home.raise_alert(kind, **changes).status_code == 422


# ----------------------------------------------------------------- answering


def test_mom_says_she_is_fine(home: Home) -> None:
    alert_id = home.raise_alert("fall").json()["id"]
    url = f"/device/alerts/{alert_id}/fine"
    assert home.api.post(url, headers=auth(home.mom)).json()["resolution"] == "parent_fine"
    assert home.api.post(url, headers=auth(home.camera)).status_code == 403
    [event] = home.timeline()
    assert (event["kind"], event["by_parent"]) == ("said_fine", True)


def test_a_false_alarm_is_on_the_timeline(home: Home) -> None:
    home.answer(home.raise_alert("fall").json()["id"], "resolve", resolution="false_alarm")
    [event] = home.timeline()
    assert (event["kind"], event["by_caregiver"]) == ("false_alarm", "Ahmed")


def test_the_first_answer_counts(home: Home, engine: Engine) -> None:
    alert_id = home.raise_alert("fall").json()["id"]
    with ThreadPoolExecutor(2) as pool:
        with engine.begin() as db:
            db.execute(text("SELECT id FROM alerts FOR UPDATE"))
            answers = [
                pool.submit(home.answer, alert_id, "resolve", resolution=resolution)
                for resolution in ("false_alarm", "false_alarm")
            ]
            time.sleep(0.4)
            assert not any(answer.done() for answer in answers)
        assert {answer.result().status_code for answer in answers} == {200}
    assert len(home.timeline()) == 1

    changed = home.answer(alert_id, "resolve", resolution="handled").json()
    assert changed["resolution"] == "false_alarm"
    assert home.answer(alert_id, "acknowledge").json()["status"] == "resolved"
    refused = home.answer(alert_id, "resolve", resolution="parent_fine")
    assert refused.status_code == 422


def test_another_family_sees_nothing(home: Home) -> None:
    alert_id = home.raise_alert().json()["id"]
    other = Home(home.api, "+201112345678")
    assert other.alerts() == []
    assert other.timeline() == []
    for how, body in (("acknowledge", {}), ("resolve", {"resolution": "handled"})):
        assert other.answer(alert_id, how, **body).status_code == 404
        url = f"{home.url}/alerts/{alert_id}/{how}"
        response = home.api.post(url, json=body or None, headers=other.ahmed.headers)
        assert response.status_code == 404
    fine = home.api.post(f"/device/alerts/{alert_id}/fine", headers=auth(other.mom))
    assert fine.status_code == 404
    for path in ("alerts", "events"):
        response = home.api.get(f"{home.url}/{path}", headers=other.ahmed.headers)
        assert response.status_code == 404
    assert home.alerts()[0]["status"] == "open"


def test_timeline_pages(home: Home) -> None:
    for _ in range(3):
        home.answer(home.raise_alert("fall").json()["id"], "resolve", resolution="false_alarm")
    everything = home.timeline()
    page = home.api.get(
        f"{home.url}/events",
        params={"limit": 2, "before": everything[0]["created_at"]},
        headers=home.ahmed.headers,
    ).json()
    assert page == everything[1:]


# -------------------------------------------------------------- live updates


def test_ahmed_hears_when_moms_phone_first_connects(home: Home) -> None:
    with connected(home.api, home.ahmed.tokens["access_token"]) as ahmed:
        home.api.get("/device/me", headers=auth(home.mom))
        assert next_change(ahmed)["topic"] == "devices"
        assert home.ahmed.devices()[0]["last_seen_at"] is not None
        # Only the first time.
        home.api.get("/device/me", headers=auth(home.mom))
        home.raise_alert()
        assert next_change(ahmed)["topic"] == "alerts"


def test_ahmed_and_mom_hear_at_once(home: Home) -> None:
    home.api.get("/device/me", headers=auth(home.mom))
    changed = {"type": "changed", "home_id": home.ahmed.home, "topic": "alerts"}
    token = home.ahmed.tokens["access_token"]
    with connected(home.api, token) as ahmed, connected(home.api, home.mom) as mom:
        started = time.monotonic()
        alert_id = home.raise_alert().json()["id"]
        assert next_change(ahmed) == changed
        assert time.monotonic() - started < 1
        assert next_change(mom) == changed

        home.answer(alert_id, "acknowledge")
        assert next_change(mom) == changed


def test_repeated_presses_nudge_again(home: Home) -> None:
    home.raise_alert()
    with connected(home.api, home.ahmed.tokens["access_token"]) as ahmed:
        home.raise_alert()
        assert next_change(ahmed)["topic"] == "alerts"


def test_other_homes_and_failed_requests_are_not_announced(home: Home) -> None:
    other = Home(home.api, "+201112345678")
    with connected(home.api, home.ahmed.tokens["access_token"]) as ahmed:
        other.raise_alert()
        home.answer(str(uuid4()), "acknowledge")
        home.api.patch(home.url, json={"parent_name": "Souad"}, headers=home.ahmed.headers)
        assert next_change(ahmed) == {
            "type": "changed",
            "home_id": home.ahmed.home,
            "topic": "home",
        }


@pytest.mark.parametrize(
    "hello", ["junk", "{}", '{"token": ""}', '{"token": "junk"}', '{"token": "rdk_junk"}']
)
def test_live_needs_a_valid_token(api: TestClient, hello: str) -> None:
    with api.websocket_connect("/live") as socket:
        socket.send_text(hello)
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
    assert closed.value.code == live_api.NOT_SIGNED_IN


def test_live_does_not_wait_forever_for_a_token(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live_api, "HELLO_TIMEOUT", 0.1)
    with api.websocket_connect("/live") as socket, pytest.raises(WebSocketDisconnect) as closed:
        socket.receive_json()
    assert closed.value.code == live_api.NOT_SIGNED_IN


def test_a_signed_out_phone_hears_nothing_more(home: Home) -> None:
    with connected(home.api, home.ahmed.tokens["access_token"]) as ahmed:
        home.api.post("/auth/sign-out", headers=home.ahmed.headers)
        home.raise_alert()
        with pytest.raises(WebSocketDisconnect) as closed:
            next_change(ahmed)
    assert closed.value.code == live_api.NOT_SIGNED_IN


def test_ping_keeps_the_phone_online_and_ends_unlinked_ones(
    home: Home, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live_api, "PING_EVERY", 0.1)
    with connected(home.api, home.mom) as mom:
        with engine.begin() as db:
            db.execute(text("UPDATE devices SET last_seen_at = now() - interval '1 hour'"))
        assert mom.receive_json() == {"type": "ping"}
        assert mom.receive_json() == {"type": "ping"}
        with engine.begin() as db:
            seen = "last_seen_at > now() - interval '1 minute'"
            query = f"SELECT count(*) FROM devices WHERE {seen}"  # noqa: S608
            assert db.scalar(text(query)) == 1
            db.execute(text("UPDATE devices SET revoked_at = now()"))
        with pytest.raises(WebSocketDisconnect) as closed:
            for _ in range(5):
                mom.receive_json()
    assert closed.value.code == live_api.NOT_SIGNED_IN


def test_live_updates_survive_a_lost_database_connection(home: Home, engine: Engine) -> None:
    with connected(home.api, home.ahmed.tokens["access_token"]) as ahmed:
        with engine.begin() as db:
            ended = db.scalar(
                text(
                    "SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity"
                    " WHERE datname = current_database() AND query ILIKE 'LISTEN%'"
                )
            )
        assert ended == 1
        # After reconnecting, it says to reload everything, as it may have missed something.
        topics = {next_change(ahmed)["topic"] for _ in range(4)}
        assert topics == {"alerts", "devices", "home", "routine"}
        home.raise_alert()
        assert next_change(ahmed)["topic"] == "alerts"
