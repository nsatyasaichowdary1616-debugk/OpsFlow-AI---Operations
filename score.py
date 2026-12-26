"""End-to-end local/demo policy evaluation in an isolated process."""

import csv, json, math, statistics, os, time, io, tempfile, contextlib
from pathlib import Path
from corpus import generate


def score(folder):
    from engine import bootstrap, ingest
    from contracts import Extraction
    from db import engine
    from extraction import gate

    out = Path("evaluation")
    cases = generate(folder)
    assert cases == json.loads((out / "manifest.json").read_text())
    rows = []
    with contextlib.redirect_stdout(io.StringIO()):
        bootstrap()
        for c in cases:
            if c["split"] != "holdout":
                continue
            data = (folder / c["file"]).read_bytes()
            d = ingest(c["file"], data, "Upload", c["file"])
            ok = not d["fallback_reason"]
            valid = True
            try:
                Extraction.model_validate(
                    {k: d[k] for k in Extraction.model_fields if k in d}
                )
            except ValueError:
                valid = False
            row = dict(
                file=c["file"],
                mode=c["mode"],
                case=c["case"],
                schema=valid,
                extracted=ok,
                expected_duplicate=c["duplicate"],
                duplicate=d["status"] == "duplicate",
                review=d["status"] == "needs_review",
                approved=d["status"] == "approved",
                ms=d["extraction_ms"],
                reason=d["fallback_reason"] or "",
            )
            for k in ("doc_number", "vendor_id", "doc_date", "tax", "total"):
                row[k] = (
                    ok and d.get(k, d["totals"].get(k)) == c[k]
                    if c["complete"]
                    else None
                )
            row["items"] = (
                ok and [x["amount"] for x in d["line_items"]] == c["items"]
                if c["complete"] and c["items"]
                else None
            )
            rows.append(row)
    assert not gate.calls
    engine.dispose()
    report = {"api_inr": 0, "inr_per_document": 0, "live_provider": "not run"}
    ratio = lambda a, b: round(a / b, 5) if b else None
    for group in ["native", "ocr"]:
        rs = [r for r in rows if r["mode"] == group]
        n = len(rs)
        ms = sorted(r["ms"] for r in rs)
        tp = sum(r["duplicate"] and r["expected_duplicate"] for r in rs)
        pos = sum(r["expected_duplicate"] for r in rs)
        found = sum(r["duplicate"] for r in rs)
        summary = dict(
            n=n,
            median_ms=statistics.median(ms),
            p95_ms=ms[math.ceil(0.95 * n) - 1],
            precision=ratio(tp, found),
            recall=ratio(tp, pos),
            false_positive_rate=ratio(found - tp, n - pos),
            false_approval_rate=ratio(sum(r["approved"] for r in rs), n),
            routing=ratio(sum(r["review"] != r["expected_duplicate"] for r in rs), n),
            failure_rate=ratio(
                sum(not r["extracted"] for r in rs if r["total"] is not None),
                sum(r["total"] is not None for r in rs),
            ),
        )
        for k in (
            "schema",
            "doc_number",
            "vendor_id",
            "doc_date",
            "total",
            "tax",
            "items",
        ):
            vals = [r[k] for r in rs if r[k] is not None]
            summary[k] = dict(
                correct=sum(vals), count=len(vals), rate=ratio(sum(vals), len(vals))
            )
        report[group] = summary
    with (out / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(
            DATA_DIR=tmp,
            DATABASE_URL="sqlite:///" + tmp + "/holdout.db",
            MODE="demo",
            PROVIDER="local",
            LOCAL_EXTRACT="1",
            DEMO_AI="0",
            S3_ENDPOINT="",
        )
        score(Path(tmp) / "papers")
