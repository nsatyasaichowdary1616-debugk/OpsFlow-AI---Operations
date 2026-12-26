"""Derive workspace diagnostics from current documents and recent events."""

from collections import Counter
from statistics import mean, median
from datetime import datetime
import math, time, os
from extraction import provider_health
from db import root


def metrics(docs, events):
    records = {d["id"]: d for d in docs if d.get("seeded") is False}
    runs = list(records.values())
    durations = sorted(d["duration"] for d in runs)
    n = len(runs)
    failures = sum(d["model_version"] == "Manual entry required" for d in runs)
    events = [e for e in events if e.get("doc") in records]
    replays = [e for e in events if e["event"] == "Checks replayed"]
    approved = [
        (
            datetime.fromisoformat(e["time"])
            - datetime.fromisoformat(records[e["doc"]]["created"])
        ).total_seconds()
        for e in events
        if e["event"] == "Approved"
    ]
    try:
        heartbeat = round(time.time() - (root / "heartbeat").stat().st_mtime)
    except OSError:
        heartbeat = None
    fallback = sum(bool(d.get("fallback_reason")) for d in runs)
    return dict(
        documents=n,
        extracted=n
        - fallback
        - failures
        + sum(
            bool(d.get("fallback_reason"))
            and d["model_version"] == "Manual entry required"
            for d in runs
        ),
        manual_failures=failures,
        fallback_rate=fallback / n if n else None,
        validation_failure_rate=sum(bool(d["validation"]) for d in runs) / n
        if n
        else None,
        duplicate=sum(d["status"] == "duplicate" for d in runs),
        pending=sum(d["status"] == "needs_review" for d in runs),
        avg_approval_seconds=round(mean(approved), 1) if approved else None,
        avg_ms=round(mean(durations), 1) if n else None,
        median_ms=median(durations) if n else None,
        p95_ms=durations[math.ceil(0.95 * n) - 1] if n else None,
        replays=len(replays),
        successful_replay_rate=sum(not e.get("errors") for e in replays) / len(replays)
        if replays
        else None,
        mail=dict(Counter(d["mail"]["status"] for d in runs)),
        heartbeat_age_s=heartbeat,
        provider=provider_health(),
        database="connected",
    )
