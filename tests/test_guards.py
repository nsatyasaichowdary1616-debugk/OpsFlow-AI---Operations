import os, json, time, hmac, secrets
from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
import api, db, engine, worker, manage

p = "/api/v1"


@pytest.fixture(scope="module")
def client():
    with TestClient(api.app) as cli:
        cli.post(p + "/reset").raise_for_status()
        yield cli


def send(client, key, data=b"%PDF-race"):
    return client.post(
        p + "/ingestions",
        files={"file": ("INV-2026-823.pdf", data)},
        headers={"Idempotency-Key": key},
    )


def test_parallel_idempotency(client):
    with ThreadPoolExecutor(4) as pool:
        responses = list(
            pool.map(lambda k: send(client, k), ["same", "same", "other", "third"])
        )
    assert all(
        r.status_code == 200
        and r.headers["X-Correlation-ID"] == r.json()["correlation_id"]
        for r in responses
    )
    docs = {r.json()["id"]: r.json() for r in responses}
    assert len(docs) == 3
    assert sum(d["status"] == "duplicate" for d in docs.values()) == 2


def test_parallel_approvals(client):
    d = client.post(p + "/simulate").json()

    def decide(_):
        return client.post(
            p + "/documents/" + d["id"] + "/decision",
            json={"version": 1, "decision": "approved"},
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(decide, range(2))) == [200, 409]


def test_limit(client, monkeypatch):
    pdf = b"%PDF" + bytes(5242880 - 4)
    assert send(client, "large", pdf).status_code == 200
    assert send(client, "big", pdf + b"0").status_code == 422
    monkeypatch.setattr(api, "slots", __import__("threading").BoundedSemaphore(0))
    assert send(client, "busy").status_code == 429


def test_transaction_recovery(client, monkeypatch):
    worker.tick()
    before = api.mirror()

    def fail(*a, **kw):
        raise db.s.exc.OperationalError("private", {}, Exception("db unavailable"))

    with monkeypatch.context() as m:
        m.setattr(engine, "log", fail)
        res = send(client, "recover", b"%PDF-retry")
        assert res.status_code == 503 and "private" not in res.text
        assert res.json()["correlation_id"] == res.headers["x-correlation-id"]
    assert before == api.mirror()
    d = send(client, "recover", b"%PDF-retry").json()
    assert d["id"] in api.mirror()
    worker.tick()
    assert (db.root / "documents.csv").read_bytes() == client.get(p + "/export").content


def test_ready_migrations(client, tmp_path):
    db.migrate()
    assert client.get("/ready").status_code == 200
    if not db.pg:
        backup = tmp_path / "copy.db"
        manage.copy_db(manage.Path(db.engine.url.database), backup)
        manage.copy_db(backup, tmp_path / "restore.db")
        with pytest.raises(FileExistsError):
            manage.copy_db(backup, tmp_path / "restore.db")


def test_auth_mail_and_redaction(client, monkeypatch, capsys):
    d = client.post(p + "/simulate").json()
    path = p + "/documents/" + d["id"]
    monkeypatch.setattr(api, "demo", False)
    for role in ("ADMIN", "OPERATOR", "REVIEWER"):
        monkeypatch.setenv(role + "_KEY", secrets.token_hex())

    def headers(role):
        return {"X-API-Key": os.environ[role + "_KEY"]}

    body = {"decision": "approved", "version": 1}
    assert client.post(path + "/decision", json=body).status_code == 401
    assert (
        client.post(
            path + "/decision", json=body, headers=headers("OPERATOR")
        ).status_code
        == 403
    )
    assert (
        client.post(p + "/rules", json={}, headers=headers("REVIEWER")).status_code
        == 403
    )
    assert client.get(p + "/state", headers=headers("ADMIN")).json()["role"] == "admin"
    reviewer = headers("REVIEWER")
    bad = client.post(
        path + "/decision",
        json={"decision": "secret@example.invalid"},
        headers=reviewer,
    )
    assert (
        bad.status_code == 422 and "secret@" not in bad.text + capsys.readouterr().out
    )
    doc = client.post(path + "/decision", json=body, headers=reviewer).json()
    mail = {k: doc["mail"][k] for k in ("body", "subject", "recipient")}

    def deliver(action, version):
        return client.post(
            path + "/mail",
            json=dict(mail, action=action, version=version),
            headers=reviewer,
        )

    assert deliver("send", 2).status_code == 403
    assert deliver("dry-run", 2).json()["mail"]["status"] == "Dry run"
    smtp = MagicMock()
    monkeypatch.setattr(api.smtplib, "SMTP_SSL", smtp)
    for k in ["SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"]:
        monkeypatch.setenv(k, secrets.token_hex())
    monkeypatch.setenv("ALLOW_SMTP_SEND", "1")
    monkeypatch.setenv("SMTP_SANDBOX_RECIPIENT", "other@example.invalid")
    assert deliver("send", 3).status_code == 403
    monkeypatch.setenv("SMTP_SANDBOX_RECIPIENT", mail["recipient"])
    assert deliver("send", 3).json()["mail"]["status"] == "Sent"
    smtp.return_value.__enter__.return_value.send_message.assert_called_once()


def test_signed_resume(client):
    d = client.post(p + "/simulate").json()

    def sign(age=0, kind="decision", tamper=False):
        raw = json.dumps(
            dict(
                timestamp=int(time.time()) - age,
                type=kind,
                id=d["id"],
                data={"version": 1, "decision": "approved"},
            )
        ).encode()
        sig = hmac.digest(os.environ["WEBHOOK_SECRET"].encode(), raw, "sha256").hex()
        return client.post(
            p + "/hook",
            content=raw + (b" " if tamper else b""),
            headers={"x-signature": sig},
        )

    assert sign(301).status_code == sign(tamper=True).status_code == 403
    assert sign(kind="bad").status_code == 422
    assert sign().json()["steps"][8:] == ["approved", "complete", "complete"]
    assert sign().status_code == 409


def test_imap(client, monkeypatch):
    for k in ["IMAP_USER", "IMAP_HOST", "IMAP_PASS"]:
        monkeypatch.setenv(k, secrets.token_hex())
    imap = MagicMock()
    monkeypatch.setattr(worker.imaplib, "IMAP4_SSL", imap)
    monkeypatch.setattr(worker, "demo", False)
    worker.tick()
    imap.assert_not_called()
    monkeypatch.setenv("ENABLE_IMAP", "1")
    box = imap.return_value.__enter__.return_value
    box.select.return_value = ("OK", [])
    box.response.return_value = ("UIDVALIDITY", [b"900"])
    msg = EmailMessage()
    msg.add_attachment(
        b"%PDF-imap", maintype="application", subtype="pdf", filename="invoice.pdf"
    )
    box.uid.side_effect = lambda op, uid, *a: (
        ("OK", [b"1 2"])
        if op == "search"
        else (("OK", [(None, msg.as_bytes())]) if uid == b"1" else ("NO", []))
    )
    for _ in range(4):
        worker.tick()
    assert (
        sum(d["source"] == "IMAP" for d in client.get(p + "/state").json()["documents"])
        == 1
    )
    with db.tx(False) as c:
        assert sorted(
            j["state"] for j in c.scalars(db.s.select(db.jobs.c.payload))
        ) == ["dead-letter", "done"]
