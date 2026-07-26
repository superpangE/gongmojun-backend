from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_now():
    r = client.get("/now")
    assert r.status_code == 200
    body = r.json()
    assert "now" in body
    parsed = datetime.fromisoformat(body["now"])
    assert parsed.utcoffset().total_seconds() == 9 * 3600
