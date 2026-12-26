from contextlib import nullcontext
from db import *
from contracts import *
from extraction import fixture, pdf, names, extract_result
import re, time, hashlib
from fastapi import HTTPException
from decimal import Decimal


def check(test, message="Record changed. Refresh and retry.", status=409):
    if not test:
        raise HTTPException(status, message)


def norm(x):
    return " ".join(x.upper().split())


def business(f, rules):
    number = norm(f["doc_number"])
    if rules["normalize"]:
        number = re.sub("[^A-Z0-9]", "", number)
    return json.dumps(
        [norm(f["vendor_id"]), number, f["doc_date"], f["totals"]["total"]]
    )


def vendor(c, f):
    v = get(c, settings, "vendors").get(norm(f["vendor_id"]))
    return v if v and v["active"] else None


def assess(c, d):
    r = get(c, settings, "rules")
    v = vendor(c, d)
    t = d["totals"]
    errors = []
    if abs(t["subtotal"] + t["tax"] - t["total"]) > r["tolerance"]:
        errors.append("Subtotal and tax do not match total")
    if d["line_items"] and sum(i["amount"] for i in d["line_items"]) != t["subtotal"]:
        errors.append("Line amounts do not match subtotal")
    extras = d.get("details") or {}
    tax_parts = [extras.get(k) for k in ("cgst", "sgst", "igst")]
    if (
        any(x is not None for x in tax_parts)
        and sum(x or 0 for x in tax_parts) != t["tax"]
    ):
        errors.append("Tax components do not reconcile")
    if v and extras.get("vendor_gstin") and extras["vendor_gstin"] != v["gstin"]:
        errors.append("GSTIN mismatch")
    if extras.get("warnings"):
        errors.append("Extraction warning requires field review")
    if d["currency"] != "INR":
        errors.append("Only INR is enabled")
    if not t["total"] or not t["subtotal"]:
        errors.append("Enter positive amounts")
    if d["doc_number"].startswith("UNREAD-"):
        errors.append("Enter document number")
    if not v:
        errors.append("Unknown or inactive vendor")
    if d["doc_date"] > date.today().isoformat():
        errors.append("Future document date")
    d.update(
        validation=errors,
        vendor_verification=dict(verified=bool(v), gstin=v["gstin"] if v else None),
    )
    return (
        not errors
        and (
            (demo and d["model_version"] == "Sample fixture")
            or (
                not demo
                and d["model_version"] == "Text parser"
                and os.getenv("ALLOW_TEMPLATE_AUTO") == "1"
            )
        )
        and r["auto"]
        and d["doc_type"] == "invoice"
        and min(d["confidence"].values(), default=0) >= r["confidence"]
        and t["total"] <= v["threshold"]
    )


def draft(c, d):
    v = vendor(c, d)
    state = d["status"].replace("_", " ")
    total = Decimal(d["totals"]["total"]) / 100
    due = (date.fromisoformat(d["doc_date"]) + datetime.timedelta(days=15)).isoformat()
    from string import Template

    details = d.get("details") or {}
    terms = details.get("payment_terms") or "15 days"
    if details.get("due_date"):
        due = details["due_date"]
    elif details.get("payment_terms"):
        due = "confirm with vendor"
    title = {
        "approved": "Invoice approved",
        "rejected": "Invoice rejected",
        "duplicate": "Duplicate submission",
    }.get(state, "Invoice received")
    if state == "needs review" and d["validation"]:
        title = "Missing or inconsistent information"
    if d["model_version"] == "Manual entry required":
        title = "Processing failure"
    note = {
        "duplicate": "This submission is linked to the original record.",
        "rejected": "Reason: " + d.get("reason", ""),
    }.get(state, "")
    if state == "needs review" and d["validation"]:
        note = "Please provide corrected or missing fields."
    # Plain text only. Values are substituted once and cannot execute template code.
    body = Template(
        "Hello $vendor,\n\n$title · $number\nInvoice date: $day\nAmount: $currency $amount\nPayment terms: $terms (due $due).\nStatus: $state.\n$note\n\nRegards,\nOperations"
    ).substitute(
        vendor=d["vendor_id"],
        title=title,
        number=d["doc_number"],
        day=d["doc_date"],
        currency=d["currency"],
        amount=f"{total:,.2f}",
        terms=terms,
        due=due,
        state=state,
        note=note,
    )
    d["mail"] = dict(
        subject=" ".join(f"{d['doc_number']} · {title}".splitlines()),
        recipient=v["email"] if v else "",
        body=body,
        status="Draft",
    )


def timeline(d):
    state = d["status"]
    result = ["complete"] * 11
    if state == "duplicate":
        result[5:] = ["blocked"] + ["skipped"] * 5
    elif state == "needs_review":
        result[8:] = ["waiting", "draft", "pending"]
    else:
        result[8] = state
    if d["validation"]:
        result[4] = "exception"
    if not d["vendor_verification"]["verified"]:
        result[6] = "exception"
    d["steps"] = result


def save(c, d, event, actor="system"):
    d["version"] += 1
    timeline(d)
    key = business(d, get(c, settings, "rules"))
    orig = c.scalar(
        s.select(docs.c.id).where(docs.c.business == key, docs.c.id != d["id"])
    )
    check(not orig, "A matching invoice already exists. Open the original record.")
    c.execute(docs.update().where(docs.c.id == d["id"]).values(payload=d, business=key))
    log(
        c,
        d,
        event,
        actor,
        status=d["status"],
        version=d["version"],
        steps=d["steps"],
        errors=d["validation"],
        revision={k: d[k] for k in Fields.model_fields},
    )


def ingest(
    filename,
    data,
    source,
    key,
    fields=None,
    created=None,
    duration=None,
    connection=None,
):
    start = time.monotonic()
    h = hashlib.sha256(data).hexdigest()
    with nullcontext(connection) if connection is not None else tx(False) as c:
        found = get(c, keys, key)
        if found:
            check(found["hash"] == h, "Idempotency key reused with different content")
            return traced(get(c, docs, found["id"]))
        epoch = get(c, settings, "epoch")
    f, model, reason = (
        extract_result(filename, data)
        if fields is None
        else (fields, "Sample fixture", None)
    )
    f = Extraction.model_validate(f).model_dump(mode="json")
    i = uid()
    d = dict(
        **f,
        id=i,
        correlation_id=uid()
        if connection is not None
        else (trace.get() or {}).get("id") or uid(),
        file_sha256=h,
        filename=filename,
        source=source,
        created=created or now(),
        version=1,
        model_version=model,
        extraction_ms=round((time.monotonic() - start) * 1000),
        seeded=connection is not None,
        fallback_reason=reason,
        duplicate_check={},
        automatic=False,
    )
    with nullcontext(connection) if connection is not None else tx() as c:
        check(epoch == get(c, settings, "epoch"), "Workspace reset. Retry upload.")
        found = get(c, keys, key)
        if found:
            check(found["hash"] == h, "Idempotency key reused with different content")
            return traced(get(c, docs, found["id"]))
        b = business(f, get(c, settings, "rules"))
        orig = c.scalar(s.select(docs.c.id).where(docs.c.hash == h))
        method = "SHA-256"
        if not orig:
            orig = c.scalar(s.select(docs.c.id).where(docs.c.business == b))
            method = "Business key"
        eligible = assess(c, d)
        if orig:
            d.update(
                status="duplicate", duplicate_check=dict(original=orig, method=method)
            )
        else:
            d.update(
                automatic=eligible, status="approved" if eligible else "needs_review"
            )
        draft(c, d)
        timeline(d)
        blob(h, data)
        d["duration"] = duration or max(1, round((time.monotonic() - start) * 1000))
        ExtractedDocument.model_validate(
            {k: d[k] for k in ExtractedDocument.model_fields}
        )
        c.execute(
            docs.insert().values(
                id=i,
                hash=None if orig else h,
                business=None if orig else b,
                payload=d,
                created=d["created"],
            )
        )
        c.execute(keys.insert().values(id=key, payload=dict(hash=h, id=i)))
        log(
            c,
            d,
            "Ingested",
            status=d["status"],
            steps=d["steps"],
            errors=d["validation"],
            revision=f,
        )
        if model == "Manual entry required":
            log(c, d, "Extraction failed", status="dead-letter")
    return d


def seed(reset=False):
    with tx() as c:
        if get(c, settings, "epoch"):
            if get(c, settings, "demo") != demo:
                raise RuntimeError("Use separate demo and production databases")
            if not reset:
                return
        put(c, settings, "demo", demo)
        if reset:
            check(demo, "Production reset disabled", 403)
            for table_ in (keys, docs, jobs):
                c.execute(table_.delete())
        put(c, settings, "epoch", uid())
        put(c, settings, "number", 246)
        put(
            c,
            settings,
            "rules",
            dict(auto=demo, normalize=True, confidence=90, tolerance=0),
        )
        put(
            c,
            settings,
            "vendors",
            {
                norm(n): Vendor(
                    name=n,
                    gstin=f"29ABCDE{i + 1000}F1Z5",
                    email="billing@" + n.split()[0].lower() + ".example",
                    threshold=3500000,
                ).model_dump()
                for i, n in enumerate(names)
            }
            if demo
            else {},
        )
        log(c, {}, "Workspace initialized")
        if not demo:
            return
        for index in range(38):
            n = 208 + index
            stamp = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(
                minutes=2 + (37 - index) * 13 + max(0, 32 - index) * 218
            )
            f = fixture(
                n, "enquiry" if n == 239 else "invoice", stamp.date().isoformat()
            )
            note = ""
            if n == 243:
                f["totals"]["tax"] += 20000
            if n == 240:
                f["vendor_id"] = "Summit Goods"
            if n in (228, 237, 242):
                f = prev
                note = "" if n == 228 else "Copy"
            payload = pdf(f, note)
            ingest(
                f["doc_number"] + ".pdf",
                payload,
                "Email" if index % 3 else "Upload",
                "seed" + str(n),
                f,
                stamp.isoformat(),
                430 + n * 337 % 2180,
                connection=c,
            )
            prev = f


def bootstrap():
    migrate()
    seed()
