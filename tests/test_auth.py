import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app import auth, db
from app.main import app

client = TestClient(app)


def _make_user() -> dict:
    # provider_id 는 (provider, provider_id) UNIQUE 제약 때문에 테스트마다 고유해야 한다.
    return db.create_user(provider="kakao", provider_id=str(uuid.uuid4()), nickname="홍길동")


def _expired_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"user_id": user_id, "iat": now - timedelta(days=8), "exp": now - timedelta(days=1)}
    return jwt.encode(payload, auth.get_jwt_secret(), algorithm=auth.ALGORITHM)


def test_me_without_token_is_401():
    r = client.get("/me")
    assert r.status_code == 401


def test_me_with_invalid_token_is_401():
    r = client.get("/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_me_with_valid_token_returns_user():
    user = _make_user()
    token = auth.create_access_token(user["id"])

    r = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert r.status_code == 200
    assert r.json() == {
        "id": user["id"],
        "provider": "kakao",
        "nickname": "홍길동",
    }


def test_me_status_without_token_is_not_logged_in():
    r = client.get("/me/status")
    assert r.status_code == 200
    assert r.json() == {"logged_in": False}


def test_me_status_with_valid_token_is_logged_in():
    user = _make_user()
    token = auth.create_access_token(user["id"])

    r = client.get("/me/status", headers={"Authorization": f"Bearer {token}"})

    assert r.status_code == 200
    assert r.json() == {
        "logged_in": True,
        "user": {"id": user["id"], "provider": "kakao", "nickname": "홍길동"},
    }


def test_me_status_with_expired_token_is_401_not_silently_logged_out():
    user = _make_user()
    token = _expired_token(user["id"])

    r = client.get("/me/status", headers={"Authorization": f"Bearer {token}"})

    assert r.status_code == 401
