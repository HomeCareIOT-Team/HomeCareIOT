"""Medicines and routine, from the caregiver's app to the parent's phone."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from raaey_api.api.routine import _today
from raaey_api.models import Reminder, ReminderStatus, RoutineItem, RoutineType
from tests.helpers import auth, error_code
from tests.test_alerts import Home, connected, next_change

CAIRO = ZoneInfo("Africa/Cairo")
EVERY_DAY = [0, 1, 2, 3, 4, 5, 6]


class Routine(Home):
    def __init__(self, api: TestClient, engine: Engine, phone: str = "+201012345678") -> None:
        super().__init__(api, phone)
        self.engine = engine

    def put(self, item_id: str | None = None, **changes: Any) -> httpx2.Response:
        body = {
            "type": "med",
            "name": "Concor 5 mg",
            "minute_of_day": 840,
            "days": EVERY_DAY,
            "remind": True,
        } | changes
        url = f"{self.url}/routine/{item_id or uuid4()}"
        return self.api.put(url, json=body, headers=self.ahmed.headers)

    def due(self, **changes: Any) -> dict[str, Any]:
        """An item that was due ten minutes ago, added yesterday."""
        at = datetime.now(CAIRO) - timedelta(minutes=10)
        item = self.put(minute_of_day=at.hour * 60 + at.minute, **changes).json()
        with self.engine.begin() as db:
            db.execute(
                text("UPDATE routine_items SET scheduled_at = now() - interval '1 day'"),
            )
        found: dict[str, Any] = next(i for i in self.seen_by_mom() if i["id"] == item["id"])
        return found

    def seen_by_ahmed(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = self.api.get(
            f"{self.url}/routine", headers=self.ahmed.headers
        ).json()
        return items

    def seen_by_mom(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = self.api.get("/device/routine", headers=auth(self.mom)).json()
        return items

    def say(self, item: dict[str, Any], what: str, **changes: Any) -> httpx2.Response:
        body = {
            "due_at": item["today"]["due_at"],
            "answer": what,
            "at": datetime.now(UTC).isoformat(),
        } | changes
        url = f"/device/routine/{item['id']}/answer"
        return self.api.post(url, json=body, headers=auth(self.mom))

    def remind(self, item: dict[str, Any]) -> httpx2.Response:
        url = f"{self.url}/routine/{item['id']}/remind"
        return self.api.post(url, headers=self.ahmed.headers)

    def lines(self) -> list[tuple[str, str | None]]:
        return [(event["kind"], event["detail"]) for event in self.timeline()]


@pytest.fixture
def home(api: TestClient, engine: Engine) -> Routine:
    return Routine(api, engine)


@pytest.mark.database
def test_what_ahmed_adds_is_on_moms_phone(home: Routine) -> None:
    with connected(home.api, home.mom) as mom:
        added = home.put(days=[4, 0, 2])
        assert added.status_code == 200, added.text
        assert next_change(mom)["topic"] == "routine"
    [item] = home.seen_by_mom()
    assert item == added.json() == home.seen_by_ahmed()[0]
    assert item["days"] == [0, 2, 4]
    changed = home.put(item["id"], type="custom", custom_type="Physio", name="Leg exercise")
    assert changed.json()["custom_type"] == "Physio"
    assert [i["name"] for i in home.seen_by_mom()] == ["Leg exercise"]
    assert home.lines() == [
        ("routine_updated", "Leg exercise"),
        ("routine_updated", "Concor 5 mg"),
    ]


@pytest.mark.database
def test_saving_twice_or_only_switching_the_reminder_is_quiet(home: Routine) -> None:
    item_id = str(uuid4())
    home.put(item_id)
    home.put(item_id)
    home.put(item_id, remind=False)
    assert [i["remind"] for i in home.seen_by_mom()] == [False]
    assert len(home.timeline()) == 1


@pytest.mark.database
def test_removed_items_stay_removed(home: Routine) -> None:
    item = home.put().json()
    url = f"{home.url}/routine/{item['id']}"
    for _ in range(2):
        assert home.api.delete(url, headers=home.ahmed.headers).status_code == 204
    assert home.seen_by_mom() == home.seen_by_ahmed() == []
    assert home.put(item["id"]).status_code == 404


@pytest.mark.database
@pytest.mark.parametrize(
    "changes",
    [
        {"name": "  "},
        {"name": "x" * 121},
        {"minute_of_day": 1440},
        {"days": []},
        {"days": [7]},
        {"type": "custom"},
        {"custom_type": "Physio"},
    ],
)
def test_bad_items_are_refused(home: Routine, changes: dict[str, Any]) -> None:
    assert home.put(**changes).status_code == 422
    assert home.seen_by_ahmed() == []


@pytest.mark.database
def test_a_routine_has_a_limit(home: Routine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("raaey_api.api.routine.MAX_ITEMS", 1)
    item = home.put().json()
    assert error_code(home.put()) == "routine_full"
    assert home.put(item["id"], name="Aspirin").status_code == 200


@pytest.mark.database
def test_taking_it_reaches_ahmed_once(home: Routine) -> None:
    item = home.due()
    assert item["today"]["status"] == "pending"
    with connected(home.api, home.ahmed.tokens["access_token"]) as ahmed:
        assert home.say(item, "taken").status_code == 204
        assert next_change(ahmed)["topic"] == "routine"
    assert home.say(item, "taken").status_code == 204
    assert home.say(item, "later").status_code == 204
    assert home.lines()[0] == ("med_taken", "Concor 5 mg")
    assert home.timeline()[0]["by_parent"] is True
    assert sum(kind == "med_taken" for kind, _ in home.lines()) == 1
    assert home.remind(item).status_code == 200
    assert "reminder_sent" not in dict(home.lines())


@pytest.mark.database
def test_later_then_ahmed_reminds(home: Routine) -> None:
    item = home.due()
    pressed = datetime.now(UTC)
    for _ in range(2):
        home.say(item, "later", at=pressed.isoformat())
    [waiting] = home.seen_by_mom()
    assert waiting["today"]["status"] == "snoozed"
    assert datetime.fromisoformat(waiting["today"]["remind_at"]) == pressed + timedelta(minutes=30)
    for _ in range(2):
        assert home.remind(item).json()["today"]["status"] == "sent"
    [now] = home.seen_by_mom()
    assert datetime.fromisoformat(now["today"]["remind_at"]) <= datetime.now(UTC)
    assert [kind for kind, _ in home.lines()][:2] == ["reminder_sent", "remind_later"]
    assert len(home.timeline()) == 3


@pytest.mark.database
def test_an_answer_counts_even_after_the_item_was_removed(home: Routine) -> None:
    item = home.due()
    home.api.delete(f"{home.url}/routine/{item['id']}", headers=home.ahmed.headers)
    assert home.say(item, "taken").status_code == 204
    assert home.lines()[0] == ("med_taken", "Concor 5 mg")


@pytest.mark.database
def test_lunch_is_not_a_medicine(home: Routine) -> None:
    item = home.due(type="meal", name="Lunch")
    home.say(item, "taken")
    assert home.seen_by_ahmed()[0]["today"]["status"] == "taken"
    assert home.lines() == [("routine_updated", "Lunch")]


@pytest.mark.database
def test_nothing_to_remind_about(home: Routine) -> None:
    assert home.remind({"id": uuid4()}).status_code == 404
    new = home.put().json()
    with home.engine.begin() as db:
        db.execute(text("UPDATE routine_items SET scheduled_at = now() + interval '9 days'"))
    assert error_code(home.remind(new)) == "not_due"
    with home.engine.begin() as db:
        db.execute(text("UPDATE devices SET revoked_at = now() WHERE kind = 'parent_phone'"))
        db.execute(text("UPDATE routine_items SET deleted_at = now()"))
    at = datetime.now(CAIRO) - timedelta(minutes=10)
    item = home.put(minute_of_day=at.hour * 60 + at.minute).json()
    with home.engine.begin() as db:
        db.execute(text("UPDATE routine_items SET scheduled_at = now() - interval '1 day'"))
    assert error_code(home.remind(item)) == "no_phone"


@pytest.mark.database
def test_only_believable_answers(home: Routine) -> None:
    item = home.due()
    for off in (timedelta(days=-8), timedelta(hours=3)):
        when = (datetime.now(UTC) + off).isoformat()
        assert error_code(home.say(item, "taken", due_at=when)) == "not_due"
    home.say(item, "taken", at="1970-01-01T00:00:00Z")
    taken_at = datetime.fromisoformat(home.seen_by_ahmed()[0]["today"]["taken_at"])
    assert datetime.now(UTC) - taken_at < timedelta(minutes=1)


@pytest.mark.database
def test_another_family_and_the_camera_get_nothing(home: Routine) -> None:
    item = home.due()
    other = Routine(home.api, home.engine, "+201099999999")
    assert other.seen_by_mom() == []
    assert other.say(item, "taken").status_code == 404
    assert other.put(item["id"], name="Poison").status_code == 404
    assert other.remind(item).status_code == 404
    url = f"/routine/{item['id']}"
    for base in (home.url, other.url):
        assert other.api.delete(base + url, headers=other.ahmed.headers).status_code == 404
    assert other.api.get(f"{home.url}/routine", headers=other.ahmed.headers).status_code == 404
    camera = auth(home.camera)
    assert home.api.get("/device/routine", headers=camera).status_code == 403
    assert home.api.get("/device/routine").status_code == 401
    # Mom's phone answers, but can't change what the caregiver set.
    assert home.api.get(f"{home.url}/routine", headers=auth(home.mom)).status_code == 401
    [same] = home.seen_by_ahmed()
    assert (same["name"], same["today"]["status"]) == ("Concor 5 mg", "pending")


# --------------------------------------------------- which day, and which dose


def cairo(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2027, 1, day, hour, minute, tzinfo=CAIRO).astimezone(UTC)


def item_at(hour: int, minute: int = 0, **changes: Any) -> RoutineItem:
    values = {"days": EVERY_DAY, "scheduled_at": cairo(1, 0)} | changes
    return RoutineItem(id=uuid4(), type=RoutineType.MED, minute_of_day=hour * 60 + minute, **values)


def taken(at: datetime) -> Reminder:
    return Reminder(due_at=at, next_attempt_at=at, status=ReminderStatus.TAKEN, taken_at=at)


def test_days_start_on_saturday() -> None:
    saturday = cairo(2, 12)
    assert _today(item_at(14, days=[0]), [], saturday, CAIRO) is not None
    assert _today(item_at(14, days=[1, 2, 3, 4, 5, 6]), [], saturday, CAIRO) is None


def test_moving_a_medicine_already_taken_does_not_ask_for_a_second_dose() -> None:
    moved = item_at(18, scheduled_at=cairo(5, 15))
    today = _today(moved, [taken(cairo(5, 14))], cairo(5, 19), CAIRO)
    assert today is not None
    assert today.status is ReminderStatus.TAKEN
    tomorrow = _today(moved, [taken(cairo(5, 14))], cairo(6, 12), CAIRO)
    assert tomorrow is not None
    assert (tomorrow.status, tomorrow.due_at) == (ReminderStatus.PENDING, cairo(6, 18))


def test_a_time_already_past_when_added_is_for_the_next_day() -> None:
    late = item_at(14, scheduled_at=cairo(5, 15))
    assert _today(late, [], cairo(5, 16), CAIRO) is None
    assert _today(late, [], cairo(6, 9), CAIRO) is not None


def test_a_late_evening_medicine_is_still_asked_after_midnight() -> None:
    night = item_at(23, 30)
    after = _today(night, [], cairo(6, 0, 10), CAIRO)
    assert after is not None
    assert after.due_at == cairo(5, 23, 30)
    for now, rows in ((cairo(6, 0, 10), [taken(cairo(5, 23, 30))]), (cairo(6, 2), [])):
        tonight = _today(night, rows, now, CAIRO)
        assert tonight is not None
        assert tonight.due_at == cairo(6, 23, 30)
