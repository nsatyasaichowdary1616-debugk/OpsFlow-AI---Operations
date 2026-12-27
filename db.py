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

import hosting

demo = hosting.demo_mode()
root = pathlib.Path(os.getenv("DATA_DIR", "data"))
root.mkdir(exist_ok=True, parents=True)
url = hosting.database_url("sqlite:///" + str(root / "ops.db"), hosting.hosted or not demo)
pg = url.startswith("postgresql")
engine = s.create_engine(
    url,
    pool_pre_ping=True,
    hide_parameters=True,
    **(
        dict(pool_size=4, max_overflow=4, pool_timeout=10, pool_recycle=300)
        if pg
        else {}
    ),
)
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
        extraction_ms=d.get("extraction_ms"),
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


def s3_client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=os.environ["S3_ENDPOINT"],
        config=Config(connect_timeout=3, read_timeout=5, retries={"max_attempts": 2}),
    )


def verify_bytes(key, data):
    import hashlib

    if len(data) > 5242880 or hashlib.sha256(data).hexdigest() != key:
        raise OSError("Attachment integrity failure")
    return data


def blob(key, data=None):
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Invalid storage key")
    if data is not None:
        verify_bytes(key, data)
    if os.getenv("S3_ENDPOINT"):
        from botocore.exceptions import BotoCoreError, ClientError

        try:
            client = s3_client()
            bucket = os.getenv("BUCKET", "opsflow")
            if data is None:
                from contextlib import closing

                with closing(
                    client.get_object(Bucket=bucket, Key=key)["Body"]
                ) as stream:
                    return verify_bytes(key, stream.read(5242881))
            client.put_object(
                Bucket=bucket,
                Key=key,
                Body=data,
                Metadata={"file_sha256": key},
                **(
                    {"Tagging": "file_sha256=" + key}
                    if os.getenv("S3_TAGS", "1") == "1"
                    else {}
                ),
            )
        except (BotoCoreError, ClientError) as err:
            raise OSError("Storage unavailable") from err
    else:
        dest = root / key
        if data is None:
            with dest.open("rb") as f:
                return verify_bytes(key, f.read(5242881))
        tmp = root / uid()
        tmp.write_bytes(data)
        tmp.replace(dest)


def inventory():
    with tx(False) as c:
        referenced = set(c.scalars(s.select(docs.c.payload["file_sha256"].as_string())))
    if os.getenv("S3_ENDPOINT"):
        pages = (
            s3_client()
            .get_paginator("list_objects_v2")
            .paginate(Bucket=os.getenv("BUCKET", "opsflow"))
        )
        keys = (o["Key"] for page in pages for o in page.get("Contents", []))
    else:
        keys = (f.name for f in root.iterdir() if f.is_file())
    present = {k for k in keys if re.fullmatch("[0-9a-f]{64}", k)}
    return dict(
        unreferenced=sorted(present - referenced), missing=sorted(referenced - present)
    )
