"""Sign-in and linking, tried the right way and the ways an attacker would."""

import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from raaey_api.firebase import Firebase
from raaey_api.main import create_app
from raaey_api.models import Base
from raaey_api.security import Secrets
from tests.conftest import make_settings

pytestmark = pytest.mark.database

PROJECT = "raaey-test"
GOOGLE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
WRONG_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeGoogleKeys:
    """Stands in for Google's public keys."""

    offline = False

    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK:
        if self.offline:
            raise jwt.PyJWKClientConnectionError("offline")
        jwt.get_unverified_header(token)
        jwk = jwt.algorithms.RSAAlgorithm.to_jwk(GOOGLE_KEY.public_key(), as_dict=True)
        return jwt.PyJWK({**jwk, "alg": "RS256"})


def proof(phone: str = "+201012345678", key: Any = GOOGLE_KEY, **changes: Any) -> str:
    now = int(time.time())
    claims = {
        "iss": f"https://securetoken.google.com/{PROJECT}",
        "aud": PROJECT,
        "sub": f"uid-{phone}",
        "iat": now,
        "exp": now + 3600,
        "auth_time": now,
        "phone_number": phone,
        "firebase": {"sign_in_provider": "phone"},
    }
    claims = {name: value for name, value in (claims | changes).items() if value is not None}
    return jwt.encode(claims, key, "RS256", headers={"kid": "test"})


@pytest.fixture
def keys() -> FakeGoogleKeys:
    return FakeGoogleKeys()


@pytest.fixture
def api(engine: Engine, database_url: str, keys: FakeGoogleKeys) -> Iterator[TestClient]:
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {', '.join(Base.metadata.tables)} CASCADE"))
    with TestClient(create_app(make_settings(database_url), Firebase(PROJECT, keys))) as client:
        yield client


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def error_code(response: httpx2.Response) -> str:
    code: str = response.json()["error"]["code"]
    return code


def sign_in(api: TestClient, phone: str = "+201012345678") -> dict[str, Any]:
    response = api.post("/auth/sign-in", json={"firebase_token": proof(phone)})
    assert response.status_code == 200, response.text
    tokens: dict[str, Any] = response.json()
    return tokens


def refresh(api: TestClient, token: str) -> httpx2.Response:
    return api.post("/auth/refresh", json={"refresh_token": token})


class Caregiver:
    def __init__(self, api: TestClient, phone: str = "+201012345678") -> None:
        self.api = api
        self.tokens = sign_in(api, phone)
        self.headers = auth(self.tokens["access_token"])
        self.home: str = api.get("/me", headers=self.headers).json()["homes"][0]["id"]

    def code(self, kind: str = "parent_phone") -> str:
        response = self.api.post(
            f"/homes/{self.home}/link-codes", json={"kind": kind}, headers=self.headers
        )
        assert response.status_code == 201, response.text
        code: str = response.json()["code"]
        return code

    def devices(self) -> list[dict[str, Any]]:
        url = f"/homes/{self.home}/devices"
        devices: list[dict[str, Any]] = self.api.get(url, headers=self.headers).json()
        return devices


def link(api: TestClient, code: str, kind: str = "parent_phone") -> httpx2.Response:
    return api.post("/device/link", json={"code": code, "kind": kind, "name": "Phone"})


# ------------------------------------------------------------------ sign-in


def test_first_sign_in_makes_one_account_with_one_home(api: TestClient) -> None:
    first = Caregiver(api)
    me = api.get("/me", headers=first.headers).json()
    assert me["phone"] == "+201012345678"
    assert len(me["homes"]) == 1

    again = Caregiver(api)
    assert again.home == first.home
    assert api.get("/me", headers=again.headers).json()["id"] == me["id"]


@pytest.mark.parametrize(
    "changes",
    [
        {"key": WRONG_KEY},
        {"aud": "another-project"},
        {"iss": "https://securetoken.google.com/another-project"},
        {"exp": int(time.time()) - 3600},
        {"iat": int(time.time()) + 3600},
        {"auth_time": int(time.time()) - 3600},
        {"auth_time": int(time.time()) + 3600},
        {"auth_time": None},
        {"auth_time": "soon"},
        {"sub": ""},
        {"sub": None},
        {"phone_number": None},
        {"firebase": {"sign_in_provider": "password"}},
        {"firebase": None},
    ],
    ids=str,
)
def test_forged_or_unsuitable_proof_is_refused(api: TestClient, changes: dict[str, Any]) -> None:
    response = api.post("/auth/sign-in", json={"firebase_token": proof(**changes)})
    assert response.status_code == 401
    assert error_code(response) == "invalid_proof"


@pytest.mark.parametrize("algorithm", ["none", "HS256"])
def test_proof_with_a_weaker_signature_is_refused(api: TestClient, algorithm: str) -> None:
    claims = jwt.decode(proof(), options={"verify_signature": False})
    key: Any = None if algorithm == "none" else "x" * 32
    token = jwt.encode(claims, key, algorithm, headers={"kid": "test"})
    assert api.post("/auth/sign-in", json={"firebase_token": token}).status_code == 401


def test_junk_instead_of_proof(api: TestClient) -> None:
    assert api.post("/auth/sign-in", json={"firebase_token": "junk"}).status_code == 401
    assert api.post("/auth/sign-in", json={"firebase_token": ""}).status_code == 422
    assert api.post("/auth/sign-in", json={}).status_code == 422


def test_google_unreachable_is_not_the_users_fault(api: TestClient, keys: FakeGoogleKeys) -> None:
    keys.offline = True
    response = api.post("/auth/sign-in", json={"firebase_token": proof()})
    assert response.status_code == 503
    assert error_code(response) == "sign_in_unavailable"


def test_sign_in_is_off_without_a_firebase_project(engine: Engine, database_url: str) -> None:
    settings = make_settings(database_url, firebase_project_id="")
    with TestClient(create_app(settings)) as api:
        response = api.post("/auth/sign-in", json={"firebase_token": proof()})
    assert error_code(response) == "sign_in_unavailable"


def test_a_reused_number_never_opens_the_old_owners_account(api: TestClient) -> None:
    sign_in(api)
    response = api.post("/auth/sign-in", json={"firebase_token": proof(sub="someone-else")})
    assert response.status_code == 409
    assert error_code(response) == "phone_in_use"


def test_a_caregiver_can_change_their_number(api: TestClient) -> None:
    before = Caregiver(api)
    token = proof("+201112345678", sub="uid-+201012345678")
    tokens = api.post("/auth/sign-in", json={"firebase_token": token}).json()
    me = api.get("/me", headers=auth(tokens["access_token"])).json()
    assert me["phone"] == "+201112345678"
    assert me["homes"][0]["id"] == before.home


def test_signing_in_twice_at_once_makes_one_account(api: TestClient, engine: Engine) -> None:
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: sign_in(api), range(8)))
    with engine.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM users")) == 1
        assert db.scalar(text("SELECT count(*) FROM homes")) == 1


# ----------------------------------------------------------------- sessions


@pytest.mark.parametrize(
    "header", [None, "Bearer junk", "Basic abc", "Bearer ", "Bearer rdk_junk"], ids=str
)
def test_nothing_works_without_signing_in(api: TestClient, header: str | None) -> None:
    headers = {"Authorization": header} if header else {}
    for path in ("/me", "/device/me", f"/homes/{uuid4()}/devices"):
        response = api.get(path, headers=headers)
        assert response.status_code == 401, path


def test_a_self_made_or_expired_access_token_is_refused(api: TestClient) -> None:
    real = sign_in(api)["access_token"]
    claims = jwt.decode(real, options={"verify_signature": False})
    forged = jwt.encode(claims, "guessed-key" * 4, "HS256")
    ours = Secrets("test-only-" * 5)
    expired = jwt.encode(claims | {"exp": int(time.time()) - 1}, ours._access_key, "HS256")
    assert api.get("/me", headers=auth(real)).status_code == 200
    assert api.get("/me", headers=auth(forged)).status_code == 401
    assert api.get("/me", headers=auth(expired)).status_code == 401


def test_signing_out_ends_only_this_phone_at_once(api: TestClient) -> None:
    phone, tablet = Caregiver(api), Caregiver(api)
    assert api.post("/auth/sign-out", headers=phone.headers).status_code == 204
    assert api.get("/me", headers=phone.headers).status_code == 401
    assert refresh(api, phone.tokens["refresh_token"]).status_code == 401
    assert api.get("/me", headers=tablet.headers).status_code == 200


def test_refresh_replaces_the_token(api: TestClient) -> None:
    old = sign_in(api)
    new = refresh(api, old["refresh_token"]).json()
    assert new["refresh_token"] != old["refresh_token"]
    assert api.get("/me", headers=auth(new["access_token"])).status_code == 200
    assert refresh(api, new["refresh_token"]).status_code == 200
    assert refresh(api, "made-up").status_code == 401


def test_refresh_can_be_repeated_when_the_answer_got_lost(api: TestClient) -> None:
    old = sign_in(api)["refresh_token"]
    refresh(api, old)
    retried = refresh(api, old)
    assert retried.status_code == 200
    assert refresh(api, retried.json()["refresh_token"]).status_code == 200


def test_a_copied_old_token_ends_the_session(api: TestClient, engine: Engine) -> None:
    stolen = sign_in(api)["refresh_token"]
    current = refresh(api, stolen).json()
    with engine.begin() as db:
        db.execute(text("UPDATE sessions SET rotated_at = rotated_at - interval '2 minutes'"))
    assert refresh(api, stolen).status_code == 401
    assert refresh(api, current["refresh_token"]).status_code == 401
    assert api.get("/me", headers=auth(current["access_token"])).status_code == 401


def test_an_unused_session_runs_out(api: TestClient, engine: Engine) -> None:
    tokens = sign_in(api)
    with engine.begin() as db:
        db.execute(
            text(
                "UPDATE sessions SET created_at = now() - interval '61 days',"
                " expires_at = now() - interval '1 day'"
            )
        )
    assert refresh(api, tokens["refresh_token"]).status_code == 401
    assert api.get("/me", headers=auth(tokens["access_token"])).status_code == 401


def test_no_token_key_or_code_is_stored_readable(api: TestClient, engine: Engine) -> None:
    caregiver = Caregiver(api)
    code = caregiver.code()
    key = link(api, code).json()["device_key"]
    with engine.connect() as db:
        stored = " ".join(
            str(row)
            for table in ("sessions", "devices", "link_codes", "rate_limits")
            for row in db.execute(text(f"SELECT * FROM {table}"))  # noqa: S608
        )
    for secret in (*caregiver.tokens.values(), key, code, "testclient"):
        if isinstance(secret, str):
            assert secret not in stored


# ---------------------------------------------------------- homes and names


def test_names_can_be_changed(api: TestClient) -> None:
    ahmed = Caregiver(api)
    me = api.patch("/me", json={"name": "  أحمد "}, headers=ahmed.headers)
    assert me.json()["name"] == "أحمد"
    url = f"/homes/{ahmed.home}"
    home = api.patch(url, json={"parent_name": "سعاد"}, headers=ahmed.headers)
    assert home.json()["parent_name"] == "سعاد"
    assert api.get("/me", headers=ahmed.headers).json()["homes"][0]["parent_name"] == "سعاد"
    assert api.patch("/me", json={"name": "   "}, headers=ahmed.headers).status_code == 422
    assert api.patch("/me", json={"name": "x" * 81}, headers=ahmed.headers).status_code == 422


def test_one_family_cannot_reach_another(api: TestClient) -> None:
    ours, theirs = Caregiver(api), Caregiver(api, "+201112345678")
    link(api, theirs.code())
    device = theirs.devices()[0]["id"]

    def attempts(home: str) -> list[httpx2.Response]:
        return [
            api.patch(f"/homes/{home}", json={"parent_name": "x"}, headers=ours.headers),
            api.post(f"/homes/{home}/link-codes", json={"kind": "camera"}, headers=ours.headers),
            api.get(f"/homes/{home}/devices", headers=ours.headers),
            api.delete(f"/homes/{home}/devices/{device}", headers=ours.headers),
        ]

    # Their home looks exactly like one that doesn't exist.
    for real, missing in zip(attempts(theirs.home), attempts(str(uuid4())), strict=True):
        assert real.status_code == missing.status_code == 404
        assert real.json()["error"]["message"] == missing.json()["error"]["message"]
    # Nor can their device be reached through our own home.
    url = f"/homes/{ours.home}/devices/{device}"
    assert api.delete(url, headers=ours.headers).status_code == 404
    assert len(theirs.devices()) == 1


# ------------------------------------------------------------------ linking


def test_linking_moms_phone(api: TestClient) -> None:
    ahmed = Caregiver(api)
    api.patch("/me", json={"name": "Ahmed"}, headers=ahmed.headers)
    api.patch(f"/homes/{ahmed.home}", json={"parent_name": "Souad"}, headers=ahmed.headers)
    linked = link(api, ahmed.code())
    assert linked.status_code == 201

    mine = api.get("/device/me", headers=auth(linked.json()["device_key"])).json()
    assert mine["parent_name"] == "Souad"
    assert mine["caregivers"] == ["Ahmed"]
    assert mine["kind"] == "parent_phone"

    device = ahmed.devices()[0]
    assert device["last_seen_at"] is not None
    assert "key" not in str(device)


def test_a_device_key_is_not_a_caregiver_and_the_other_way_round(api: TestClient) -> None:
    ahmed = Caregiver(api)
    key = link(api, ahmed.code()).json()["device_key"]
    assert api.get("/me", headers=auth(key)).status_code == 401
    assert api.get(f"/homes/{ahmed.home}/devices", headers=auth(key)).status_code == 401
    assert api.get("/device/me", headers=ahmed.headers).status_code == 401


def test_a_code_works_once_only(api: TestClient) -> None:
    code = Caregiver(api).code()
    assert link(api, code).status_code == 201
    assert error_code(link(api, code)) == "wrong_code"


def test_two_phones_racing_for_one_code(api: TestClient, engine: Engine) -> None:
    ahmed = Caregiver(api)
    code = ahmed.code("camera")
    with ThreadPoolExecutor(2) as pool:
        # Hold the code back until both requests are waiting for it.
        with engine.begin() as db:
            db.execute(text("SELECT id FROM link_codes FOR UPDATE"))
            racers = [pool.submit(link, api, code, "camera") for _ in range(2)]
            time.sleep(0.5)
            assert not any(racer.done() for racer in racers)
        statuses = sorted(racer.result().status_code for racer in racers)
    assert statuses == [201, 400]
    assert len(ahmed.devices()) == 1


def test_wrong_old_and_replaced_codes_are_refused(api: TestClient, engine: Engine) -> None:
    ahmed = Caregiver(api)
    replaced, code = ahmed.code(), ahmed.code()
    if replaced != code:
        assert link(api, replaced).status_code == 400
    # A phone code can't link a camera.
    assert link(api, code, "camera").status_code == 400
    with engine.begin() as db:
        db.execute(
            text(
                "UPDATE link_codes SET created_at = now() - interval '1 hour',"
                " expires_at = now() - interval '1 second'"
            )
        )
    assert link(api, code).status_code == 400
    for bad in ("12345", "1234567", "abcdef", "", "١٢٣٤٥٦"):
        assert link(api, bad).status_code == 422


def test_guessing_codes_is_stopped(api: TestClient) -> None:
    ahmed = Caregiver(api)
    code = ahmed.code()
    wrong = [f"{n:06}" for n in range(11) if f"{n:06}" != code][:10]
    assert {link(api, guess).status_code for guess in wrong} == {400}
    blocked = link(api, code)
    assert blocked.status_code == 429
    assert error_code(blocked) == "too_many_tries"
    assert 0 < int(blocked.headers["Retry-After"]) <= 15 * 60


def test_a_new_phone_replaces_the_old_one(api: TestClient) -> None:
    ahmed = Caregiver(api)
    old = link(api, ahmed.code()).json()["device_key"]
    camera = link(api, ahmed.code("camera"), "camera").json()["device_key"]
    new = link(api, ahmed.code()).json()["device_key"]
    assert error_code(api.get("/device/me", headers=auth(old))) == "device_unlinked"
    assert api.get("/device/me", headers=auth(new)).status_code == 200
    assert api.get("/device/me", headers=auth(camera)).status_code == 200


def test_unlinking_stops_a_device_at_once(api: TestClient) -> None:
    ahmed = Caregiver(api)
    key = link(api, ahmed.code()).json()["device_key"]
    url = f"/homes/{ahmed.home}/devices/{ahmed.devices()[0]['id']}"
    assert api.delete(url, headers=ahmed.headers).status_code == 204
    assert ahmed.devices() == []
    assert api.get("/device/me", headers=auth(key)).status_code == 401
    assert api.delete(url, headers=ahmed.headers).status_code == 404


def test_many_requests_at_once_do_not_get_stuck(api: TestClient) -> None:
    ahmed = Caregiver(api)
    url = f"/homes/{ahmed.home}/link-codes"

    def ask(_: int) -> int:
        body = {"kind": "camera"}
        status: int = api.post(url, json=body, headers=ahmed.headers).status_code
        return status

    call: Callable[[int], int] = ask
    started = time.monotonic()
    with ThreadPoolExecutor(20) as pool:
        results = list(pool.map(call, range(20)))
    assert set(results) == {201}
    assert time.monotonic() - started < 10
