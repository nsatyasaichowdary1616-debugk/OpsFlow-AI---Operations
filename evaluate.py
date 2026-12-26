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


if __name__ == "__main__":
    run()
