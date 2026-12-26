"""Only for an isolated n8n process on a disposable runner."""

import os, base64, time, sys, secrets, tempfile
from pathlib import Path
import httpx

sys.path.insert(0, os.getcwd())
from signed import envelope


def run():
    host = "http://127.0.0.1:5678/webhook/opsflow-"

    def send(data, age=0, bad=False):
        packet, headers = envelope(data, age)
        if bad:
            headers["x-signature"] = "0" * 64
        return httpx.post(
            host + ("ingestion" if data["type"] == "ingest" else "hitl-callback"),
            json=packet,
            headers=headers,
            timeout=100,
        )

    def upload(n):
        return dict(
            type="ingest",
            filename=f"INV-2026-{n}.pdf",
            base64=base64.b64encode(
                Path("samples/interview/INV-2026-245.pdf").read_bytes()
                + str(n).encode()
            ).decode(),
            key=secrets.token_hex(),
        )

    # Use the valid threshold fixture with distinct bytes and numbers via simulation.
    a = upload(245)
    for _ in range(60):
        try:
            r = send(a)
            if r.status_code != 404:
                break
        except httpx.ConnectError:
            pass
        time.sleep(2)
    r.raise_for_status()
    doc = r.json()
    print("Ingested", doc["status"])
    assert doc["status"] == "needs_review" and send(a).json()["id"] == doc["id"]
    assert send(upload(245)).json()["duplicate_check"]["original"] == doc["id"]

    def decide(d, action):
        return dict(
            type="decision",
            id=d["id"],
            data=dict(
                version=1,
                decision=action,
                reason="policy" if action == "rejected" else "",
            ),
        )

    approval = decide(doc, "approved")
    assert (
        send(approval, bad=True).status_code >= 400
        and send(approval, age=301).status_code >= 400
    )
    assert send(approval).json()["steps"][8:] == ["approved", "complete", "complete"]
    assert send(approval).status_code >= 400
    other = httpx.post("http://127.0.0.1:8091/api/v1/simulate").json()
    assert send(decide(other, "rejected")).json()["status"] == "rejected"
    assert Path(os.environ["DATA_DIR"], "retried").exists()
    print("Eight n8n runtime checks passed")


if __name__ == "__main__":
    run()
