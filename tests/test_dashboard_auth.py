"""Login gate on the dashboard: private routes need basic auth, public ones do not."""

from __future__ import annotations

import base64
import os

os.environ.setdefault("DRY_RUN", "true")


def _client(monkeypatch, password: str | None):
    from dashboard.app import create_app
    from src import db

    if password is None:
        monkeypatch.delenv("DASHBOARD_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("DASHBOARD_PASSWORD", password)
    monkeypatch.delenv("DASHBOARD_USER", raising=False)
    db.init_db()
    return create_app(None).test_client()


def _basic(user: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def test_private_routes_need_login(monkeypatch):
    client = _client(monkeypatch, "test-only-password")
    for path in ("/", "/api/status", "/api/jobs", "/accounts"):
        assert client.get(path).status_code == 401, path
    assert client.post("/posts/run-next").status_code == 401
    assert client.get("/api/status", headers=_basic("admin", "wrong")).status_code == 401
    assert client.get("/api/status", headers=_basic("admin", "test-only-password")).status_code == 200


def test_public_routes_stay_open(monkeypatch):
    client = _client(monkeypatch, "test-only-password")
    for path in ("/healthz", "/legal", "/legal/privacy", "/tiktokIcaeOgyGv3nJ5KFUdhGxO6SiUVLmaTy8-2.txt"):
        assert client.get(path).status_code == 200, path


def test_fails_closed_without_password(monkeypatch):
    client = _client(monkeypatch, None)
    assert client.get("/api/status").status_code == 503
    assert client.get("/healthz").status_code == 200
