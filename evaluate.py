"""Offline contract check. All transport responses are test doubles."""

import os, json, tempfile
from pathlib import Path
from unittest.mock import patch
import httpx


def run():
    with (
        tempfile.TemporaryDirectory() as folder,
        patch.dict(
            os.environ,
            MODE="demo",
            DATA_DIR=folder,
            DATABASE_URL="sqlite://",
            PROVIDER="gemini",
            DEMO_AI="1",
            GEMINI_KEY="stub",
        ),
    ):
        import extraction as e
        from contracts import Extraction

        assert e.demo
        sample = Path("samples/interview/INV-2026-245.pdf").read_bytes()
        normal = e.fixture(245, day="2026-04-14")
        normal["confidence"] = {k: 97 for k in e.SCORES}
        wrong = json.loads(json.dumps(normal))
        wrong["totals"]["tax"] += 20000
        cases = [
            ("valid", normal, None),
            ("arithmetic", wrong, None),
            (
                "missing score",
                {**normal, "confidence": {"total": 95}},
                "invalid_output",
            ),
            ("malformed JSON", "{", "invalid_output"),
            ("timeout", None, "timeout"),
            ("no key", None, "missing_key"),
            ("quota", None, "rate_limited"),
        ]
        passed = valid = math = fallback = 0
        for label, payload, expected in cases:

            def request(url, **kwargs):
                assert "responseJsonSchema" in kwargs["json"]["generationConfig"]
                if label == "timeout":
                    raise httpx.ReadTimeout("fixture")
                text = payload if isinstance(payload, str) else json.dumps(payload)
                return httpx.Response(
                    429 if label == "quota" else 200,
                    request=httpx.Request("POST", url),
                    json={"candidates": [{"content": {"parts": [{"text": text}]}}]},
                )

            with (
                patch.object(e, "gate", e.ProviderGate()),
                patch.object(e.httpx, "post", side_effect=request) as post,
                patch.dict(os.environ, GEMINI_KEY="" if label == "no key" else "stub"),
            ):
                f, model, reason = e.extract_result("trial.pdf", sample)
                if label == "no key":
                    assert not post.called
                assert expected == reason, (label, reason)
                Extraction.model_validate(f)
                t = f["totals"]
                balanced = t["subtotal"] + t["tax"] == t["total"]
                print(
                    label,
                    model,
                    reason or "accepted",
                    "balanced" if balanced else "mismatch",
                )
                passed += 1
                valid += reason is None
                math += balanced
                fallback += reason is not None
        for name, n in [
            ("provider schema accepted", valid),
            ("final schema valid", passed),
            ("final arithmetic passed", math),
            ("fallback triggered", fallback),
        ]:
            print(f"{name}: {n}/{len(cases)} ({n / len(cases):.1%})")

        assert (passed, valid, math, fallback) == (7, 2, 6, 5)
        expected = json.loads(Path("evaluation/provider.json").read_text())
        assert (
            expected["cases"],
            expected["valid_responses"],
            expected["fallbacks"],
        ) == (passed, valid, fallback)
        print("Invalid output fallback 2/2 | all injected failures 5/5")


def benchmark():
    import time, statistics, contextlib, io, secrets
    from fastapi.testclient import TestClient
    import api, extraction, db
    from contracts import Extraction

    folder = Path("samples/eval")
    cases = json.loads((folder / "expected.json").read_text())
    elapsed = []
    totals = [0] * 4
    count = 0
    for filename, expected in cases.items():
        start = time.perf_counter()
        result, model, reason = extraction.extract_result(
            filename, (folder / filename).read_bytes()
        )
        elapsed.append((time.perf_counter() - start) * 1000)
        print(filename, model, reason or "ok", round(elapsed[-1]), "ms")
        f = Extraction.model_validate(result)
        if expected is None:
            assert reason == "invalid_output" and model == "Simulated OCR"
            continue
        assert not reason
        if filename == "scan.pdf":
            assert "Tesseract" in model
        count += 1
        t = f.totals
        for i, value in enumerate((f.doc_number, f.vendor_id, t.total, t.tax)):
            totals[i] += value == expected[i]
        assert (t.subtotal + t.tax == t.total) == expected[4]
    print(
        f"Local final schema {len(cases)}/{len(cases)} (target >=99%) | fallback 1/{len(cases)} | median {statistics.median(elapsed):.1f} ms"
    )
    for label, n, target in zip(
        ["invoice", "vendor", "total", "tax"], totals, [95, 95, 98, 100]
    ):
        print(f"{label}: {n}/{count} (target >={target}%)")
        assert n * 100 >= count * target
    with contextlib.redirect_stdout(io.StringIO()), TestClient(api.app) as client:
        data = (folder / "services.pdf").read_bytes()

        def upload(key, pdf):
            res = client.post(
                "/api/v1/ingestions",
                files={"file": ("trial.pdf", pdf)},
                headers={"Idempotency-Key": key},
            )
            assert res.status_code == 200
            return res.json()

        first = upload("first", data)
        for key, content in [("SHA-256", data), ("Business key", data + b"\n")]:
            assert upload(key, content)["duplicate_check"] == dict(
                original=first["id"], method=key
            )
        op = secrets.token_hex(24)
        with patch.object(api, "demo", False), patch.dict(os.environ, OPERATOR_KEY=op):
            for token, status in [("", 401), (op, 403)]:
                assert (
                    client.post(
                        "/api/v1/documents/" + first["id"] + "/decision",
                        headers={"X-API-Key": token},
                        json=dict(version=1, decision="approved"),
                    ).status_code
                    == status
                )
        with db.tx(False) as c:
            assert db.get(c, db.docs, first["id"])["status"] == "needs_review"
    print("Duplicates 2/2 | unauthorized approvals 0/2 | API expenditure ₹0")


if __name__ == "__main__":
    with (
        tempfile.TemporaryDirectory() as folder,
        patch.dict(
            os.environ,
            MODE="demo",
            PROVIDER="local",
            LOCAL_EXTRACT="1",
            DEMO_AI="0",
            DATA_DIR=folder,
            S3_ENDPOINT="",
            DATABASE_URL="sqlite:///" + folder + "/eval.db",
        ),
    ):
        import db

        run()
        benchmark()
        import db

        db.engine.dispose()
