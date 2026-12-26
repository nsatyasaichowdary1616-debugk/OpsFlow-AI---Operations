import re
from contextvars import ContextVar

trace = ContextVar("trace", default=None)


def traced(d):
    if trace.get() is not None and d.get("correlation_id"):
        trace.get()["id"] = d["correlation_id"]
    return d


import os, pathlib, json, datetime, uuid
import sqlalchemy as s
from contextlib import contextmanager

demo = os.getenv("MODE", "demo") == "demo"
root = pathlib.Path(os.getenv("DATA_DIR", "data"))
root.mkdir(exist_ok=True, parents=True)
url = os.getenv("DATABASE_URL", "sqlite:///" + str(root / "ops.db"))
pg = url.startswith("postgresql")
engine = s.create_engine(url, pool_pre_ping=True)
m = s.MetaData()


def table(name, *cols):
    return s.Table(
        name,
        m,
        s.Column("id", s.String(128), primary_key=True),
        s.Column("payload", s.JSON, nullable=False),
        *cols,
    )


docs = table(
    "documents",
    s.Column("hash", s.String(64), unique=True),
    s.Column("business", s.Text, unique=True),
    s.Column("created", s.String, index=True),
)
keys = table("requests")
settings = table("settings")
logs = table(
    "audit_logs",
    s.Column("stamp", s.String, index=True),
    s.Column("doc", s.String, index=True),
)
jobs = table("jobs")


def migrate():
    with tx() as c:
        m.create_all(c)
        path = pathlib.Path("migrations") / ("postgres.sql" if pg else "sqlite.sql")
        for sql in path.read_text().split("-- next"):
            c.exec_driver_sql(sql.strip())


@contextmanager
def tx(write=True):
    with engine.begin() as c:
        if write:
            if pg:
                c.exec_driver_sql("SELECT pg_advisory_xact_lock(723045)")
            else:
                c.exec_driver_sql("BEGIN IMMEDIATE")
        yield c


def get(c, t, id):
    return c.scalar(s.select(t.c.payload).where(t.c.id == id))


def put(c, t, id, data):
    if not c.execute(t.update().where(t.c.id == id).values(payload=data)).rowcount:
        c.execute(t.insert().values(id=id, payload=data))


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def uid():
    return uuid.uuid4().hex


def safe_event(data):
    # Preserve the trace and validation facts. Free text belongs in the document only.
    safe = dict(data)
    if "reason" in safe:
        safe["reason"] = "[redacted]"
    if not re.fullmatch(
        r"(INV|ENQ)-[0-9]{4}-[0-9]{3,6}|SIM-[A-F0-9]{8}|", str(safe.get("number", ""))
    ):
        safe["number"] = "[redacted]"
    if safe.get("revision"):
        safe["revision"] = {
            k: v
            for k, v in safe["revision"].items()
            if k in ("totals", "doc_type", "currency", "confidence")
        }
    return safe


def log(c, d, event, actor="system", **extra):
    traced(d)
    stamp = now()
    data = dict(
        epoch=get(c, settings, "epoch"),
        time=stamp,
        doc=d.get("id", ""),
        number=d.get("doc_number", ""),
        correlation_id=d.get("correlation_id", (trace.get() or {}).get("id", "")),
        file_sha256=d.get("file_sha256", ""),
        model_version=d.get("model_version"),
        fallback_reason=d.get("fallback_reason"),
        event=event,
        actor=actor,
        **extra,
    )
    c.execute(
        logs.insert().values(
            id=uid(), stamp=stamp, doc=data["doc"], payload=safe_event(data)
        )
    )
    print(
        json.dumps(
            dict(
                timestamp=stamp,
                event=event.split(":")[0],
                correlation_id=data["correlation_id"],
                actor=actor,
            )
        ),
        flush=True,
    )


def blob(key, data=None):
    if os.getenv("S3_ENDPOINT"):
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "s3",
            endpoint_url=os.environ["S3_ENDPOINT"],
            config=Config(
                connect_timeout=3, read_timeout=5, retries={"max_attempts": 2}
            ),
        )
        bucket = os.getenv("BUCKET", "opsflow")
        if data is None:
            return client.get_object(Bucket=bucket, Key=key)["Body"].read()
        client.put_object(
            Bucket=bucket, Key=key, Body=data, Tagging="file_sha256=" + key
        )
    else:
        dest = root / key
        if data is None:
            return dest.read_bytes()
        tmp = root / uid()
        tmp.write_bytes(data)
        tmp.replace(dest)
