from engine import *
import identities
import hosting
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request, Header, UploadFile
from fastapi.responses import JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from collections import deque, defaultdict
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteError
import threading
import base64, hmac, io, csv, email.message, smtplib, ssl


def config():
    if hosting.hosted and not hosting.origins:
        raise RuntimeError("Set CORS_ORIGINS to the exact hosted frontend origin")
    if hosting.hosted or not demo:
        if (
            pg
            and engine.url.host not in ("db", "localhost", "127.0.0.1")
            and engine.url.query.get("sslmode") != "verify-full"
        ):
            raise RuntimeError("Remote PostgreSQL requires sslmode=verify-full")
        from urllib.parse import urlparse

        endpoint = urlparse(os.getenv("S3_ENDPOINT", ""))
        if (
            endpoint.hostname not in (None, "localhost", "127.0.0.1", "minio")
            and endpoint.scheme != "https"
        ):
            raise RuntimeError("Remote storage requires HTTPS")
        required = [
            "ADMIN_KEY",
            "REVIEWER_KEY",
            "WEBHOOK_SECRET",
            "DATABASE_URL",
        ]
        if not demo or os.getenv("S3_ENDPOINT"):
            required += ["S3_ENDPOINT", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"]
        if not demo and os.getenv("PROVIDER") in ("openai", "gemini"):
            required += ["MODEL", os.environ["PROVIDER"].upper() + "_KEY"]
        if os.getenv("VIEWER_KEY") and (
            len(os.environ["VIEWER_KEY"]) < 24
            or any(
                os.environ["VIEWER_KEY"] == os.getenv(k)
                for k in required[:3] + ["OPERATOR_KEY"]
            )
        ):
            raise RuntimeError("Use a distinct viewer key of 24+ characters")
        if os.getenv("OPERATOR_KEY") and (
            len(os.environ["OPERATOR_KEY"]) < 24
            or any(os.environ["OPERATOR_KEY"] == os.getenv(k) for k in required[:3])
        ):
            raise RuntimeError("Use a distinct operator credential of 24+ characters")
        if os.getenv("ALLOW_SMTP_SEND") == "1":
            required += ["SMTP_HOST", "SMTP_SANDBOX_RECIPIENT"]
        if os.getenv("ENABLE_IMAP") == "1":
            required += ["IMAP_HOST"]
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
slots = threading.BoundedSemaphore(4)


def failure(status, detail):
    return JSONResponse(
        {
            "detail": detail,
            "error": {"code": f"http_{status}"},
            "correlation_id": trace.get()["id"],
        },
        status,
    )


@app.exception_handler(StarletteError)
async def http_error(req, exc):
    return failure(exc.status_code, exc.detail)


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return failure(422, "Invalid request fields")


@app.middleware("http")
async def protect(req: Request, call_next):
    path = req.url.path
    if path.startswith("/api/"):
        origin = req.headers.get("origin")
        if origin not in hosting.origins and (
            req.headers.get("sec-fetch-site") == "cross-site"
            or (origin and origin != str(req.base_url).rstrip("/"))
        ):
            return failure(403, "Cross-site request")
        if req.method == "POST" and (
            not req.headers.get("content-length", "").isdigit()
            or int(req.headers["content-length"]) > 7500000
        ):
            return failure(413, "Request too large or unknown size")
        t = time.monotonic()
        if len(limits) >= 4096 and req.client.host not in limits:
            for host in list(limits):
                if limits[host][-1] < t - 60:
                    del limits[host]
            if len(limits) >= 4096:
                return failure(429, "Busy. Retry later.")
        bucket = limits[req.client.host]
        while bucket and bucket[0] < t - 60:
            bucket.popleft()
        if len(bucket) >= 240:
            return failure(429, "Rate limited. Retry in one minute.")
        bucket.append(t)
        req.state.role = "admin"
        req.state.actor = "demo-reviewer"
        if hosting.hosted or not demo:
            key = req.headers.get("X-API-Key", "").encode()
            if path == p + "/hook":
                req.state.role = req.state.actor = "n8n"
            else:
                token = req.headers.get("Authorization", "")
                who = (
                    identities.lookup(identities.digest(key.decode("latin1")))
                    if key
                    else identities.resolve(token[7:])
                    if token.startswith("Bearer ")
                    else None
                )
                if not who:
                    return failure(401, "Sign in with API key")
                req.state.actor, role = who
                req.state.role = role
                if path == p + "/session" and req.method == "POST" and key:
                    session = identities.issue(identities.digest(key.decode("latin1")))
                    return (
                        JSONResponse({"token": session})
                        if session
                        else failure(429, "Session capacity reached")
                    )
                if path == p + "/logout" and req.method == "POST":
                    identities.resolve(token[7:], True)
                    return JSONResponse({"ok": True})
                if role == "viewer" and req.method != "GET":
                    return failure(403, "Read only")
                if role != "admin" and path.rstrip("/") in (
                    p + "/rules",
                    p + "/vendors",
                ):
                    return failure(403, "Admin access required")
                if (
                    role == "operator"
                    and req.method != "GET"
                    and not (
                        path == p + "/ingestions"
                        or path.endswith(("/replay", "/retry"))
                    )
                ):
                    return failure(403, "Reviewer access required")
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


@app.middleware("http")
async def telemetry(req: Request, call_next):
    token = trace.set({"id": uid()})
    started = time.monotonic()
    try:
        try:
            response = await call_next(req)
        except (s.exc.SQLAlchemyError, OSError):
            response = failure(503, "Dependency unavailable. Retry later.")
        except Exception:
            response = failure(500, "Internal error")
        response.headers["X-Correlation-ID"] = trace.get()["id"]
        response.headers["Cache-Control"] = "no-store"
        if req.url.path.startswith("/api/") or response.status_code >= 400:
            print(
                json.dumps(
                    dict(
                        timestamp=now(),
                        route=getattr(req.scope.get("route"), "path", "unknown"),
                        status=response.status_code,
                        correlation_id=trace.get()["id"],
                        role=getattr(req.state, "role", "anonymous"),
                        ms=round((time.monotonic() - started) * 1000),
                    )
                ),
                flush=True,
            )
        return response
    finally:
        trace.reset(token)


# Wrap auth and telemetry so browser preflights need no credentials and
# allowlisted clients can read errors and correlation IDs on failed requests.
if hosting.origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(hosting.origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-API-Key"],
        expose_headers=["X-Correlation-ID"],
    )


def reset_enabled():
    return demo and not hosting.hosted and hosting.flag("ENABLE_RESET_ENDPOINT")


def smtp_enabled():
    return (
        not demo
        and os.getenv("ALLOW_SMTP_SEND") == "1"
        and bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_SANDBOX_RECIPIENT"))
    )


@app.get("/ready")
def ready():
    from manage import schema_ok

    check(
        health()["ready"] and schema_ok() and pathlib.Path("dist/index.html").is_file(),
        "Not ready",
        503,
    )
    return {"ready": True, "database": "postgresql" if pg else "sqlite", "demo": demo}


@app.get("/health")
def health():
    with tx(False) as c:
        check(bool(get(c, settings, "epoch")), "Not initialized", 503)
        return {"ready": True}


def read(c, id):
    d = get(c, docs, id)
    check(d, "Document missing", 404)
    return traced(d)


@app.get(p + "/state")
def state(req: Request):
    from monitoring import metrics

    with tx(False) as c:
        result = dict(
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
            reset_enabled=reset_enabled(),
            auth_required=hosting.hosted or not demo,
            actor=req.state.actor,
            role=req.state.role,
            smtp=smtp_enabled(),
        )
        result["operations"] = metrics(result["documents"], result["logs"])
        return result


@app.post(p + "/reset")
def reset():
    check(reset_enabled(), "Reset disabled", 403)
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
    check(not re.search(r"[\x00-\x1f/\\:]", filename), "Unsafe file name", 422)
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
    check(key.strip() and key.isprintable(), "Invalid idempotency key", 422)
    check(slots.acquire(blocking=False), "Extraction busy. Retry later.", 429)
    try:
        return ingest(filename, data, source, key)
    finally:
        slots.release()


@app.post(p + "/ingestions")
def upload(file: UploadFile, idempotency_key: str = Header()):
    mime = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg"}.get(
        pathlib.Path(file.filename or "").suffix.lower()
    )
    check(
        file.content_type in (None, "application/octet-stream", mime),
        "File MIME mismatch",
        422,
    )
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
            details=None,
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
                smtp_enabled()
                and v
                and v["email"] == b.recipient == os.getenv("SMTP_SANDBOX_RECIPIENT"),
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
        except (
            smtplib.SMTPRecipientsRefused,
            smtplib.SMTPAuthenticationError,
            smtplib.SMTPSenderRefused,
        ):
            result = "Failed"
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
            req.headers.get("x-signature", "")
            if req.headers.get("x-signature", "").isascii()
            else "",
        ),
        "Invalid signature",
        403,
    )
    try:
        b = json.loads(raw)
        check(
            isinstance(b, dict) and type(b.get("timestamp")) is int,
            "Invalid webhook",
            422,
        )
        check(abs(time.time() - int(b["timestamp"])) < 300, "Expired", 403)
        if b["type"] == "decision":
            check(
                isinstance(b["id"], str) and isinstance(b["data"], dict),
                "Invalid decision",
                422,
            )
            return await run_in_threadpool(
                decide, b["id"], Decision(**b["data"]), "n8n"
            )
        check(
            b["type"] == "ingest"
            and all(isinstance(b[k], str) for k in ("filename", "base64", "key")),
            "Invalid ingestion",
            422,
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
