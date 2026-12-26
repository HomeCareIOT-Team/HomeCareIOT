"""Shared by the tests: fake Google proofs, and a signed-in caregiver."""

import time
from typing import Any

import httpx2
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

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
