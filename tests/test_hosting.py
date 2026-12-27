"""Deployment policies and a real hosted-mode startup on disposable PostgreSQL."""
import os
import secrets
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

import api
import db
import hosting


def test_database_configuration(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert hosting.database_url("sqlite:///local.db", False) == "sqlite:///local.db"
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        hosting.database_url("sqlite:///local.db", True)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///wrong.db")
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        hosting.database_url("", True)
    for scheme in ("postgres", "postgresql", "postgresql+psycopg"):
        suffix = "://user:p%40ss@db/app?sslmode=verify-full"
        monkeypatch.setenv("DATABASE_URL", scheme + suffix)
        assert hosting.database_url("", True) == "postgresql+psycopg" + suffix
    monkeypatch.setenv("DEMO_MODE", "false")
    with pytest.raises(RuntimeError, match="conflicts"):
        hosting.demo_mode()
    monkeypatch.delenv("MODE")
    assert not hosting.demo_mode()


def test_origin_list(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example/, https://test.example")
    assert hosting.allowed_origins() == ("https://app.example", "https://test.example")
    for bad in ("*", "https://*.example", "http://public.example", "https://x/path",
                "https://user@x", "null"):
        monkeypatch.setenv("CORS_ORIGINS", bad)
        with pytest.raises(RuntimeError):
            hosting.allowed_origins()


def test_reset_denied_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_RESET_ENDPOINT")
    with TestClient(api.app) as cli:
        assert cli.get("/health").json() == {"ready": True}
        before = cli.get("/api/v1/state").json()
        assert not before["reset_enabled"]
        for value in (None, "false", "0"):
            if value:
                monkeypatch.setenv("ENABLE_RESET_ENDPOINT", value)
            assert cli.post("/api/v1/reset").status_code == 403
        assert cli.get("/api/v1/state").json()["epoch"] == before["epoch"]
        monkeypatch.setenv("ENABLE_RESET_ENDPOINT", "true")
        monkeypatch.setattr(api, "demo", False)
        assert not api.reset_enabled()


def test_hosted_startup(tmp_path):
    env = dict(os.environ, HOSTED="true", ENABLE_RESET_ENDPOINT="true",
               CORS_ORIGINS="https://app.example", DATA_DIR=str(tmp_path),
               DATABASE_URL=db.url.replace("postgresql+psycopg://", "postgres://"),
               ADMIN_KEY=secrets.token_hex(24), REVIEWER_KEY=secrets.token_hex(24))
    if not db.pg:
        result = subprocess.run([sys.executable, "-c", "import db"], env=env,
                                capture_output=True, text=True, timeout=30)
        assert result.returncode and "PostgreSQL DATABASE_URL" in result.stderr
        return
    subprocess.run([sys.executable, "-c", """
import os
from fastapi.testclient import TestClient
from api import app
origin = "https://app.example"
headers = {"Origin": origin, "Sec-Fetch-Site": "cross-site"}
with TestClient(app) as cli:
    assert cli.get("/ready").json()["database"] == "postgresql"
    path = "/api/v1/session"
    preflight = {**headers, "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "X-API-Key, Authorization, Idempotency-Key"}
    assert cli.options(path, headers=preflight).status_code == 200
    other = {"Origin": "https://untrusted.example"}
    assert cli.options(path, headers={**preflight, **other}).status_code == 400
    key = {"X-API-Key": os.environ["ADMIN_KEY"]}
    assert cli.post(path, headers={**headers, **other, **key}).status_code == 403
    unauth = cli.get("/api/v1/state", headers=headers)
    assert unauth.status_code == 401
    assert unauth.headers["Access-Control-Allow-Origin"] == origin
    token = cli.post(path, headers={**headers, **key}).json()["token"]
    headers["Authorization"] = "Bearer " + token
    res = cli.get("/api/v1/state", headers=headers)
    assert res.headers["X-Correlation-ID"]
    state = res.json()
    assert state["demo"] and state["auth_required"] and not state["smtp"]
    assert not state["reset_enabled"]
    assert cli.post("/api/v1/reset", headers=headers).status_code == 403
    assert cli.get("/api/v1/state", headers=headers).json()["epoch"] == state["epoch"]
"""], env=env, check=True, timeout=60)
