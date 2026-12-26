from engine import *
from fastapi import FastAPI, Request, Header, UploadFile
from fastapi.responses import JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from collections import deque, defaultdict
from contextlib import asynccontextmanager
import base64, hmac, io, csv, email.message, smtplib, ssl


def config():
    if os.getenv("MODE", "demo") not in ("production", "demo"):
        raise RuntimeError("MODE must be demo or production")
    if not demo:
        required = [
            "ADMIN_KEY",
            "REVIEWER_KEY",
            "WEBHOOK_SECRET",
            "DATABASE_URL",
            "S3_ENDPOINT",
            "AWS_ACCESS_KEY_ID",
            "AWS_SECRET_ACCESS_KEY",
        ]
        if os.getenv("PROVIDER") in ("openai", "gemini"):
            required += ["MODEL", os.environ["PROVIDER"].upper() + "_KEY"]
        if os.getenv("SMTP_HOST"):
            required += ["SMTP_FROM", "SMTP_USER", "SMTP_PASS"]
        if os.getenv("IMAP_HOST"):
            required += ["IMAP_USER", "IMAP_PASS"]
        missing = [k for k in required if not os.getenv(k)]
        if missing:
            raise RuntimeError("Missing " + ",".join(missing))
        if (
            any(
                os.getenv(k) in ("demo-storage-local", "local-demo-signature")
                for k in required
            )
            or "demo-local-only@" in url
        ):
            raise RuntimeError("Replace all demo credentials")
        if (
            not pg
            or len({os.environ[k] for k in required[:3]}) < 3
            or any(len(os.environ[k]) < 24 for k in required[:3])
        ):
            raise RuntimeError("Use PostgreSQL and distinct 24+ character keys")


@asynccontextmanager
async def lifespan(app):
    config()
    bootstrap()
    yield


app = FastAPI(title="OpsFlow AI", lifespan=lifespan)
p = "/api/v1"
limits = defaultdict(deque)


@app.middleware("http")
async def protect(req: Request, call_next):
    path = req.url.path
    if path.startswith("/api/"):
        if req.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Cross-site request"}, 403)
        if req.method == "POST" and (
            not req.headers.get("content-length", "").isdigit()
            or int(req.headers["content-length"]) > 7500000
        ):
            return JSONResponse({"detail": "Request too large or unknown size"}, 413)
        bucket = limits[req.client.host]
        t = time.monotonic()
        while bucket and bucket[0] < t - 60:
            bucket.popleft()
        if len(bucket) >= 240:
            return JSONResponse({"detail": "Rate limited. Retry in one minute."}, 429)
        bucket.append(t)
        req.state.actor = "demo-reviewer"
        if not demo:
            key = req.headers.get("X-API-Key", "")
            if path == p + "/hook":
                req.state.actor = "n8n"
            elif hmac.compare_digest(key, os.environ["ADMIN_KEY"]):
                req.state.actor = "admin"
            elif hmac.compare_digest(key, os.environ["REVIEWER_KEY"]):
                req.state.actor = "reviewer"
            else:
                return JSONResponse({"detail": "Sign in with API key"}, 401)
            if req.state.actor == "reviewer" and path in (p + "/rules", p + "/vendors"):
                return JSONResponse({"detail": "Admin access required"}, 403)
    res = await call_next(req)
    if path != "/docs":
        res.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-src 'self' blob:; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'"
        )
    res.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "SAMEORIGIN",
        }
    )
    return res


@app.get("/health")
def health():
    with tx(False) as c:
        return {"ready": bool(get(c, settings, "epoch"))}


def read(c, id):
    d = get(c, docs, id)
    check(d, "Document missing", 404)
    return d


@app.get(p + "/state")
def state(req: Request):
    with tx(False) as c:
        return dict(
            epoch=get(c, settings, "epoch"),
            documents=c.scalars(
                s.select(docs.c.payload).order_by(docs.c.created.desc())
            ).all(),
            database="PostgreSQL" if pg else "SQLite",
            mirror=mirror_status(c),
            logs=[
                safe_event(x)
                for x in c.scalars(
                    s.select(logs.c.payload).order_by(logs.c.stamp.desc()).limit(1500)
                ).all()
            ],
            vendors=get(c, settings, "vendors"),
            rules=get(c, settings, "rules"),
            demo=demo,
            actor=req.state.actor,
            smtp=not demo and bool(os.getenv("SMTP_HOST")),
        )


@app.post(p + "/reset")
def reset():
    check(demo, "Demo only", 403)
    seed(True)
    return {"ok": True}


@app.post(p + "/simulate")
def simulate():
    check(demo, "Demo only", 403)
    with tx() as c:
        n = get(c, settings, "number") or 246
        put(c, settings, "number", n + 1)
    f = fixture(n)
    f.update(fixture(245), doc_number=f"INV-2026-{n}")
    return ingest(f["doc_number"] + ".pdf", pdf(f), "Email", uid(), f)


def receive(filename, data, source, key):
    ext = pathlib.Path(filename).suffix.lower()
    check(
        0 < len(data) <= 5242880
        and ext in (".png", ".pdf", ".jpg")
        and len(filename) <= 180,
        "Use PDF, PNG or JPG up to 5 MB",
        422,
    )
    check(
        data.startswith(
            {".png": b"\x89PNG", ".pdf": b"%PDF", ".jpg": b"\xff\xd8"}[ext]
        ),
        "File contents do not match extension",
        422,
    )
    check(0 < len(key) <= 128, "Invalid idempotency key", 422)
    return ingest(filename, data, source, key)


@app.post(p + "/ingestions")
def upload(file: UploadFile, idempotency_key: str = Header()):
    return receive(
        file.filename or "", file.file.read(5242881), "Upload", idempotency_key
    )


@app.get(p + "/documents/{id}/file")
def attachment(id: str):
    with tx(False) as c:
        d = read(c, id)
    data = blob(d["file_sha256"])
    return Response(
        data,
        media_type="application/pdf"
        if data.startswith(b"%PDF")
        else "image/png"
        if data.startswith(b"\x89PNG")
        else "image/jpeg",
    )


@app.get(p + "/documents/{id}/preview")
def preview(id: str):
    from preview_image import first_page

    with tx(False) as c:
        d = read(c, id)
    data = blob(d["file_sha256"])
    try:
        return Response(first_page(data), media_type="image/png")
    except Exception:
        raise HTTPException(422, "Preview unavailable")


def pending(c, id, version):
    d = read(c, id)
    check(d["version"] == version and d["status"] == "needs_review")
    return d


@app.post(p + "/documents/{id}/edit")
def edit(id: str, b: Edit, req: Request):
    with tx() as c:
        d = pending(c, id, b.version)
        d.update(
            b.fields.model_dump(mode="json"),
            model_version="Human revision",
            confidence={},
        )
        assess(c, d)
        draft(c, d)
        save(c, d, "Fields saved", req.state.actor)
        return d


def decide(id, b, actor):
    with tx() as c:
        d = pending(c, id, b.version)
        assess(c, d)
        if b.decision == "approved":
            check(not d["validation"], "Resolve validation errors first", 422)
        else:
            check(b.reason, "A rejection reason is required", 422)
        d.update(status=b.decision, reason=b.reason)
        draft(c, d)
        save(c, d, b.decision.title(), actor)
        if b.reason:
            log(c, d, "Rejection reason", actor, reason=b.reason)
        return d


@app.post(p + "/documents/{id}/decision")
def decision(id: str, b: Decision, req: Request):
    return decide(id, b, req.state.actor)


@app.post(p + "/documents/{id}/replay")
def replay(id: str, req: Request, version: int):
    with tx(False) as c:
        d = pending(c, id, version)
    extracted = (
        extract_result(d["filename"], blob(d["file_sha256"]))
        if d["model_version"] == "Manual entry required"
        else None
    )
    with tx() as c:
        d = pending(c, id, version)
        if extracted:
            d.update(
                extracted[0], model_version=extracted[1], fallback_reason=extracted[2]
            )
        assess(c, d)
        draft(c, d)
        save(c, d, "Checks replayed", req.state.actor)
        return d


@app.post(p + "/documents/{id}/mail")
def mail(id: str, b: Mail, req: Request):
    actor = req.state.actor
    with tx() as c:
        d = read(c, id)
        check(
            d["version"] == b.version
            and d["mail"]["status"]
            not in ("Sent", "Sending", "Simulated send", "Delivery uncertain")
        )
        check(d["status"] != "duplicate", "Duplicate blocked")
        if b.action != "save":
            check(d["status"] == "approved", "Approval required", 403)
        status = {
            "save": "Draft",
            "dry-run": "Dry run",
            "send": "Simulated send" if demo else "Sending",
        }[b.action]
        if status == "Sending":
            v = vendor(c, d)
            check(
                os.getenv("SMTP_HOST") and v and v["email"] == b.recipient,
                "Configure SMTP and use verified vendor address",
                403,
            )
        d["mail"] = dict(b.model_dump(exclude={"version", "action"}), status=status)
        save(c, d, "Email · " + status, actor)
    if status == "Sending":
        try:
            msg = email.message.EmailMessage()
            msg["From"] = os.environ["SMTP_FROM"]
            msg["To"] = b.recipient
            msg["Subject"] = b.subject
            msg.set_content(b.body)
            with smtplib.SMTP_SSL(
                os.environ["SMTP_HOST"],
                int(os.getenv("SMTP_PORT", "465")),
                timeout=8,
                context=ssl.create_default_context(),
            ) as server:
                server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
                server.send_message(msg)
            result = "Sent"
        except Exception:
            result = "Delivery uncertain"
        with tx() as c:
            d = read(c, id)
            d["mail"]["status"] = result
            save(c, d, "Email · " + result, actor)
    return d


@app.post(p + "/vendors")
def vendors(b: Vendor, req: Request):
    with tx() as c:
        vs = get(c, settings, "vendors")
        vs[norm(b.name)] = b.model_dump()
        put(c, settings, "vendors", vs)
        log(c, {}, "Vendor saved", req.state.actor)


@app.post(p + "/rules")
def rules(b: Rules, req: Request):
    with tx() as c:
        current = get(c, settings, "rules")
        if b.normalize != current["normalize"]:
            rows = c.scalars(
                s.select(docs.c.payload).where(docs.c.business != None)
            ).all()
            vals = {d["id"]: business(d, b.model_dump()) for d in rows}
            check(
                len(set(vals.values())) == len(vals),
                "This rule conflicts with existing invoices",
            )
            c.execute(docs.update().values(business=None))
            for i, k in vals.items():
                c.execute(docs.update().where(docs.c.id == i).values(business=k))
        put(c, settings, "rules", b.model_dump())
        log(c, {}, "Rules saved", req.state.actor)


@app.post(p + "/hook")
async def hook(req: Request):
    raw = await req.body()
    secret = os.getenv("WEBHOOK_SECRET")
    check(
        secret
        and hmac.compare_digest(
            hmac.digest(secret.encode(), raw, "sha256").hex(),
            req.headers.get("x-signature", ""),
        ),
        "Invalid signature",
        403,
    )
    try:
        b = json.loads(raw)
        check(abs(time.time() - int(b["timestamp"])) < 300, "Expired", 403)
        if b["type"] == "decision":
            return await run_in_threadpool(
                decide, b["id"], Decision(**b["data"]), "n8n"
            )
        return await run_in_threadpool(
            receive,
            b["filename"],
            base64.b64decode(b["base64"], validate=True),
            "Webhook",
            b["key"],
        )
    except (KeyError, ValueError, TypeError):
        raise HTTPException(422, "Invalid webhook")


def render_csv(c):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["id", "number", "minor_units", "status"])
    for d in c.scalars(s.select(docs.c.payload).order_by(docs.c.id)):
        w.writerow([d["id"], "'" + d["doc_number"], d["totals"]["total"], d["status"]])
    return out.getvalue()


def mirror():
    with tx(False) as c:
        return render_csv(c)


def mirror_status(c):
    path = root / "documents.csv"
    try:
        with path.open("rb") as f:
            content = f.read()
            stamp = os.fstat(f.fileno()).st_mtime
        return dict(
            status="In sync" if content == render_csv(c).encode() else "Out of date",
            written_at=datetime.datetime.fromtimestamp(
                stamp, datetime.timezone.utc
            ).isoformat(),
            rows=max(0, sum(1 for _ in csv.reader(io.StringIO(content.decode()))) - 1),
        )
    except FileNotFoundError:
        return {"status": "No worker snapshot"}
    except (OSError, UnicodeError, csv.Error):
        return {"status": "Snapshot unreadable"}


@app.get(p + "/export")
def export():
    return Response(mirror(), media_type="text/csv")


app.mount("/assets", StaticFiles(directory="dist/assets", check_dir=False))


@app.get("/{path:path}")
def home(path: str):
    return FileResponse("dist/index.html")


@app.post(p + "/jobs/{id}/retry")
def retry(id: str, req: Request):
    with tx() as c:
        job = get(c, jobs, id)
        check(job and job["state"] == "dead-letter", "Job already handled")
        put(c, jobs, id, dict(state="pending", attempts=0))
        log(c, {}, "Retry requested", req.state.actor, job=id)
