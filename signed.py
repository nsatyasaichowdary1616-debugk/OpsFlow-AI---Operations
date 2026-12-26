"""Generate signed n8n request in memory. Do not log the signature or payload."""

import hashlib, hmac, json, time, os


def envelope(data, age=0):
    payload = json.dumps(
        dict(data, timestamp=int(time.time()) - age), separators=(",", ":")
    )
    signature = hmac.digest(
        os.environ["WEBHOOK_SECRET"].encode(), payload.encode(), "sha256"
    ).hex()
    return {"payload": payload}, {"x-signature": signature}


if __name__ == "__main__":
    import httpx, uuid, base64
    from pathlib import Path

    raw = Path("samples/interview/INV-2026-245.pdf").read_bytes()
    packet, headers = envelope(
        dict(
            type="ingest",
            filename="INV-2026-245.pdf",
            base64=base64.b64encode(raw).decode(),
            key=uuid.uuid4().hex,
        )
    )
    r = httpx.post(
        "http://127.0.0.1:5678/webhook/opsflow-ingestion",
        headers=headers,
        json=packet,
        timeout=40,
    )
    r.raise_for_status()
    print(r.json()["correlation_id"])
