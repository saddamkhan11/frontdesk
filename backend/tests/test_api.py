"""API-level checks that need no database: auth is required everywhere."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok():
    assert client.get("/health").json() == {"status": "ok"}


def test_protected_endpoints_need_a_token():
    for method, path in [("get", "/me"), ("get", "/complaints"), ("get", "/dues"),
                         ("post", "/chat"), ("post", "/reminders/send"), ("get", "/documents")]:
        r = getattr(client, method)(path, json={} if method == "post" else None) if method == "post" \
            else getattr(client, method)(path)
        assert r.status_code == 401, (path, r.status_code)
