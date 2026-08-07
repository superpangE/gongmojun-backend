import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

from app import auth, db, kakao
from app.main import app

client = TestClient(app)


def _mock_transport(token_response: httpx.Response, profile_response: httpx.Response | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "kauth.kakao.com":
            return token_response
        if request.url.host == "kapi.kakao.com":
            assert profile_response is not None
            return profile_response
        raise AssertionError(f"unexpected request to {request.url}")

    return httpx.MockTransport(handler)


@pytest.fixture(autouse=True)
def _reset_transport():
    yield
    kakao._transport_override = None


def test_login_kakao_new_user_is_created_and_returns_bearer_token():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(200, json={"access_token": "kakao-access-token"}),
        profile_response=httpx.Response(
            200,
            json={
                "id": 111222333,
                "kakao_account": {"profile": {"nickname": "홍길동"}},
            },
        ),
    )

    r = client.post("/auth/kakao", json={"code": "valid-code"})

    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    payload = jwt.decode(body["access_token"], auth.get_jwt_secret(), algorithms=[auth.ALGORITHM])
    user = db.get_user_by_id(payload["user_id"])
    assert user["provider"] == "kakao"
    assert user["provider_id"] == "111222333"
    assert user["nickname"] == "홍길동"


def test_login_kakao_existing_user_is_reused_not_duplicated():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(200, json={"access_token": "kakao-access-token"}),
        profile_response=httpx.Response(
            200, json={"id": 999888777, "properties": {"nickname": "재로그인유저"}}
        ),
    )

    first = client.post("/auth/kakao", json={"code": "code-1"})
    second = client.post("/auth/kakao", json={"code": "code-2"})

    assert first.status_code == 200 and second.status_code == 200

    first_user_id = jwt.decode(
        first.json()["access_token"], auth.get_jwt_secret(), algorithms=[auth.ALGORITHM]
    )["user_id"]
    second_user_id = jwt.decode(
        second.json()["access_token"], auth.get_jwt_secret(), algorithms=[auth.ALGORITHM]
    )["user_id"]
    assert first_user_id == second_user_id
    assert db.get_user_by_provider("kakao", "999888777") is not None


def test_login_kakao_issued_token_works_with_me():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(200, json={"access_token": "kakao-access-token"}),
        profile_response=httpx.Response(200, json={"id": 555, "properties": {"nickname": "미유저"}}),
    )

    login = client.post("/auth/kakao", json={"code": "valid-code"})
    token = login.json()["access_token"]

    me = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert me.status_code == 200
    assert me.json()["nickname"] == "미유저"


def test_login_kakao_missing_nickname_consent_does_not_500():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(200, json={"access_token": "kakao-access-token"}),
        profile_response=httpx.Response(200, json={"id": 424242, "kakao_account": {}, "properties": {}}),
    )

    r = client.post("/auth/kakao", json={"code": "valid-code"})

    assert r.status_code == 200
    user = db.get_user_by_provider("kakao", "424242")
    assert user["nickname"]


def test_login_kakao_rejected_code_is_401():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(400, json={"error": "invalid_grant"})
    )

    r = client.post("/auth/kakao", json={"code": "bad-code"})

    assert r.status_code == 401


def test_login_kakao_invalid_client_credentials_is_401():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(400, json={"error": "invalid_client", "error_code": "KOE010"})
    )

    r = client.post("/auth/kakao", json={"code": "any-code"})

    assert r.status_code == 401


def test_login_kakao_server_5xx_is_503():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(502, text="bad gateway")
    )

    r = client.post("/auth/kakao", json={"code": "any-code"})

    assert r.status_code == 503


def test_login_kakao_no_response_is_503():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    kakao._transport_override = httpx.MockTransport(handler)

    r = client.post("/auth/kakao", json={"code": "any-code"})

    assert r.status_code == 503


def test_login_kakao_profile_server_error_is_503():
    kakao._transport_override = _mock_transport(
        token_response=httpx.Response(200, json={"access_token": "kakao-access-token"}),
        profile_response=httpx.Response(500, text="internal error"),
    )

    r = client.post("/auth/kakao", json={"code": "valid-code"})

    assert r.status_code == 503


def test_login_kakao_does_not_send_client_secret_when_unset(monkeypatch):
    monkeypatch.delenv("KAKAO_CLIENT_SECRET", raising=False)
    seen_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "kauth.kakao.com":
            seen_requests.append(request)
            return httpx.Response(200, json={"access_token": "kakao-access-token"})
        return httpx.Response(200, json={"id": 1, "properties": {"nickname": "x"}})

    kakao._transport_override = httpx.MockTransport(handler)

    client.post("/auth/kakao", json={"code": "valid-code"})

    assert len(seen_requests) == 1
    assert b"client_secret" not in seen_requests[0].content
