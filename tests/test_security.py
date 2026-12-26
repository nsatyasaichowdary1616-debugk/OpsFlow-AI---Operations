import pytest, json, os, time, secrets, hashlib
import api, db, identities
from fastapi.testclient import TestClient
from pathlib import Path

p = "/api/v1"


@pytest.fixture
def cli():
    with TestClient(api.app, base_url="https://testserver") as c:
        yield c


def test_identity(cli, monkeypatch, tmp_path):
    monkeypatch.setattr(api, "demo", False)
    path = tmp_path / "ids.json"
    monkeypatch.setenv("IDENTITY_FILE", str(path))
    key = secrets.token_urlsafe(32)
    path.write_text(
        json.dumps({"agent07": {"digest": identities.digest(key), "role": "viewer"}})
    )
    assert cli.post(p + "/rules", json={}).status_code == 401
    assert cli.post(p + "/session", headers={"X-API-Key": "bad"}).status_code == 401

    def login():
        token = cli.post(p + "/session", headers={"X-API-Key": key}).json()["token"]
        return {"Authorization": "Bearer " + token}

    headers = login()
    res = cli.get(p + "/state", headers=headers)
    assert (
        res.json()["actor"] == "agent07"
        and key not in res.text
        and headers["Authorization"][7:] not in res.text
    )
    for action in (
        "rules",
        "reset",
        "simulate",
        "vendors",
        "ingestions",
        "documents/example/decision",
        "documents/example/mail",
    ):
        assert cli.post(p + "/" + action, headers=headers, json={}).status_code == 403
    assert cli.post(p + "/logout", headers=headers).status_code == 200
    assert cli.get(p + "/state", headers=headers).status_code == 401
    monkeypatch.setenv("SESSION_SECONDS", "0")
    assert cli.get(p + "/state", headers=login()).status_code == 401


def test_files(cli, monkeypatch):
    def upload(name, mime):
        return cli.post(
            p + "/ingestions",
            files={"file": (name, b"%PDFintegrity", mime)},
            headers={"Idempotency-Key": secrets.token_hex()},
        )

    for name, mime in [("../unsafe.pdf", "application/pdf"), ("a.pdf", "image/jpeg")]:
        assert upload(name, mime).status_code == 422

    def fail(*a):
        raise OSError()

    import engine

    with monkeypatch.context() as m:
        m.setattr(engine, "blob", fail)
        assert upload("ok.pdf", "application/pdf").status_code == 503
    d = upload("ok.pdf", "application/pdf").json()
    assert d["status"] == "needs_review"
    path = db.root / d["file_sha256"]
    path.write_bytes(b"changed")
    try:
        assert cli.get(p + "/documents/" + d["id"] + "/file").status_code == 503
    finally:
        path.write_bytes(b"%PDFintegrity")


def test_public_boundary():
    text = Path("OFFLINE_DEMO.html").read_text(encoding="utf8").lower()
    assert "default-src 'none'" in text
    assert not any(
        k in text
        for k in (
            "<script",
            "<form",
            "<iframe",
            "/api/",
            "mailto:",
            "http://",
            "https://",
            "x-api-key",
        )
    )
    assert text.count("<section>") == 4
