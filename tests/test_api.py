import tempfile, os, time, hashlib, hmac, json

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["MODE"] = "demo"
os.environ["WEBHOOK_SECRET"] = "test-only"
os.environ.pop("S3_ENDPOINT", None)
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "sqlite:///" + os.environ["DATA_DIR"] + "/test.db"
)
from fastapi.testclient import TestClient
from api import app
import pytest


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as client:
        yield client


p = "/api/v1"


def upload(c, key, data=b"%PDFa", name="INV-2026-719.pdf"):
    return c.post(
        p + "/ingestions",
        files={"file": (name, data)},
        headers={"Idempotency-Key": key},
    )


def test_duplicates(cli):
    a = upload(cli, "k").json()
    assert upload(cli, "k").json()["id"] == a["id"]
    assert upload(cli, "k", b"%PDFb").status_code == 409
    for k, content, reason in [
        ("k2", b"%PDFa", "SHA-256"),
        ("k3", b"%PDFc", "Business key"),
    ]:
        b = upload(cli, k, content).json()
        assert b["duplicate_check"] == dict(original=a["id"], method=reason)
        assert (
            cli.post(
                p + "/documents/" + b["id"] + "/decision",
                json={"version": 1, "decision": "approved"},
            ).status_code
            == 409
        )


def test_unknown_and_size(cli):
    assert (
        upload(cli, "test", b"%PDF123", "example.pdf").json()["model_version"]
        == "Simulated OCR"
    )
    assert upload(cli, "Z", b"%PDF" + b"a" * 5242880).status_code == 422
    assert upload(cli, "bad", b"bad").status_code == 422


def test_edit_and_approval(cli):
    d = cli.post(p + "/simulate").json()
    assert d["totals"]["total"] == 4850000
    path = p + "/documents/" + d["id"]
    mail = {**d["mail"], "action": "dry-run", "version": 1}
    del mail["status"]
    assert cli.post(path + "/mail", json=mail).status_code == 403
    f = {k: d[k] for k in ["doc_date", "doc_number", "vendor_id"]}
    f["totals"] = dict(subtotal=10, tax=20, total=30)
    assert cli.post(path + "/edit", json=dict(version=1, fields=f)).status_code == 200
    b = dict(decision="approved", version=2)
    assert cli.post(path + "/decision", json=b).json()["status"] == "approved"
    assert cli.post(path + "/decision", json=b).status_code == 409
    mail.update(version=3)
    assert cli.post(path + "/mail", json=mail).json()["mail"]["status"] == "Dry run"
    mail.update(version=4, action="send")
    assert (
        cli.post(path + "/mail", json=mail).json()["mail"]["status"] == "Simulated send"
    )


def test_mismatch_and_reject(cli):
    for n in ["unknown", "mismatch"]:
        d = upload(cli, n, ("%PDF" + n).encode(), "INV-2026-800" + n + ".pdf").json()
        assert d["validation"]
        path = p + "/documents/" + d["id"] + "/decision"
        for decision in ("approved", "rejected"):
            assert (
                cli.post(path, json=dict(version=1, decision=decision)).status_code
                == 422
            )
        assert (
            "Wrong"
            in cli.post(
                path, json=dict(version=1, decision="rejected", reason="Wrong")
            ).json()["mail"]["body"]
        )


def test_signed(cli):
    raw = json.dumps(
        dict(
            timestamp=int(time.time()),
            type="ingest",
            filename="image.jpg",
            base64="/9gBAg==",
            key="h",
        )
    ).encode()
    assert cli.post(p + "/hook", content=raw).status_code == 403
    assert (
        cli.post(
            p + "/hook",
            content=raw,
            headers={"x-signature": hmac.digest(b"test-only", raw, "sha256").hex()},
        ).status_code
        == 200
    )


def test_recheck_and_reset(cli):
    d = cli.post(p + "/simulate").json()
    assert d["steps"][8] == "waiting"
    base = p + "/documents/" + d["id"]
    d = cli.post(base + "/replay?version=1").json()
    assert d["version"] == 2
    d = cli.post(base + "/decision", json=dict(version=2, decision="approved")).json()
    assert d["steps"][8:] == ["approved", "complete", "complete"]
    assert cli.post(p + "/reset").status_code == 200
    assert len(cli.get(p + "/state").json()["documents"]) == 38


def test_immutable(cli):
    from db import tx, logs
    from sqlalchemy.exc import DBAPIError

    with pytest.raises(DBAPIError):
        with tx() as c:
            c.execute(logs.delete())


def test_native_and_timeout(monkeypatch):
    import extraction

    monkeypatch.setattr(extraction, "demo", False)
    monkeypatch.setenv("PROVIDER", "local")
    monkeypatch.setattr(
        extraction,
        "native",
        lambda data: (
            "Vendor: ABC\nInvoice: A1\nDate: 2026-01-01\nCurrency: INR\nSubtotal: 0.10\nTax: 0.20\nTotal: 0.30"
        ),
    )
    assert extraction.extract("file.pdf", b"")[0]["totals"]["total"] == 30
    monkeypatch.setenv("PROVIDER", "ollama")

    def fail(*args):
        raise TimeoutError

    monkeypatch.setattr(extraction, "ai", fail)
    assert extraction.extract("file.pdf", b"")[1] == "Manual entry required"
    monkeypatch.setattr(extraction, "demo", True)
    assert extraction.extract("file.pdf", b"")[1] == "Simulated OCR"


def test_vendor(cli):
    assert (
        cli.post(
            p + "/vendors",
            json=dict(
                name="ABC", gstin="bad", email="vendor@example.com", threshold=1000
            ),
        ).status_code
        == 422
    )
    assert (
        cli.post(
            p + "/vendors",
            json=dict(
                name="ABC",
                gstin="29ABCDE1000F1Z5",
                email="vendor@example.com",
                threshold=1000,
            ),
        ).status_code
        == 200
    )


def test_contract_eval():
    import evaluate

    evaluate.run()


def test_fallback_audit(cli, monkeypatch):
    monkeypatch.setenv("PROVIDER", "gemini")
    monkeypatch.setenv("DEMO_AI", "1")
    monkeypatch.delenv("GEMINI_KEY", raising=False)
    d = upload(cli, "nokey", b"%PDF021", "incoming.pdf").json()
    log = next(x for x in cli.get(p + "/state").json()["logs"] if x["doc"] == d["id"])
    assert (
        log["fallback_reason"] == "missing_key"
        and log["model_version"] == "Simulated OCR"
    )
    assert (
        log["correlation_id"] == d["correlation_id"]
        and log["file_sha256"] == d["file_sha256"]
    )
    assert d["status"] == "needs_review"
    assert "vendor_id" not in log["revision"]
    cli.post(
        p + "/documents/" + d["id"] + "/decision",
        json=dict(version=1, decision="rejected", reason="private@example.com"),
    )
    assert "private@example.com" not in json.dumps(cli.get(p + "/state").json()["logs"])


def test_interview_files(cli):
    from pathlib import Path

    folder = Path("samples/interview")

    def post(name, key):
        return upload(cli, key, (folder / name).read_bytes(), name).json()

    name = "INV-2026-245.pdf"
    original = post(name, "orig")
    original_id = original["duplicate_check"].get("original", original["id"])
    assert post(name, "again")["duplicate_check"] == {
        "method": "SHA-256",
        "original": original_id,
    }
    assert post("INV-2026-245-copy.pdf", "copy")["duplicate_check"] == {
        "method": "Business key",
        "original": original_id,
    }
    bad = post("INV-2026-243-mismatch.pdf", "err")
    t = bad["totals"]
    assert bad["validation"] and t["subtotal"] + t["tax"] - t["total"] == 20000
    assert post("ENQUIRY-2026-301.pdf", "enq")["doc_type"] == "enquiry"


def test_worker_snapshot(cli):
    import worker
    from db import root

    worker.tick()

    def status():
        return cli.get(p + "/state").json()["mirror"]["status"]

    assert status() == "In sync"
    assert (root / "documents.csv").read_bytes() == cli.get(p + "/export").content
    cli.post(p + "/simulate")
    assert status() == "Out of date"
    worker.tick()
    assert status() == "In sync"


def test_preview(cli):
    d = cli.get(p + "/state").json()["documents"][0]
    file = p + "/documents/" + d["id"]
    assert cli.get(file + "/preview").content.startswith(b"\x89PNG")
    assert cli.get(file + "/file").content.startswith(b"%PDF")
