"""CI only, targeting a disposable Compose project with no other hosted data."""

import httpx, uuid
from pathlib import Path

with httpx.Client(base_url="http://127.0.0.1:8091") as client:
    assert client.get("/health").json() == {"ready": True}
    assert client.get("/ready").json() == {
        "ready": True,
        "database": "sqlite",
        "demo": True,
    }
    assert client.get("/analytics").content == client.get("/").content
    assert len(client.get("/api/v1/state").json()["documents"]) == 38

    def upload():
        r = client.post(
            "/api/v1/ingestions",
            files={
                "file": ("unknown.pdf", Path("samples/eval/services.pdf").read_bytes())
            },
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        r.raise_for_status()
        return r.json()

    d = upload()
    assert (
        d["model_version"] == "Simulated OCR"
        and upload()["duplicate_check"]["original"] == d["id"]
    )
    assert d["id"] in client.get("/api/v1/export").text
