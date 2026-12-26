"""Idempotent schema maintenance. SQLite copies never overwrite existing files."""

import argparse, sqlite3
from pathlib import Path
import db


def schema_ok():
    with db.engine.connect() as c:
        inspector = db.s.inspect(c)
        for table in db.m.tables.values():
            if not inspector.has_table(table.name) or not set(table.c.keys()) <= {
                v["name"] for v in inspector.get_columns(table.name)
            }:
                return False
            if inspector.get_pk_constraint(table.name)["constrained_columns"] != ["id"]:
                return False
        unique = {
            tuple(row["column_names"])
            for row in inspector.get_unique_constraints("documents")
        }
        if not {("hash",), ("business",)} <= unique:
            return False
        if db.pg:
            return bool(
                c.exec_driver_sql(
                    "SELECT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='audit_logs'::regclass AND tgname='immutable' AND tgenabled='O') AND to_regclass('document_fields') IS NOT NULL"
                ).scalar()
            )
        return (
            c.exec_driver_sql(
                "SELECT count(*) FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_logs' AND name IN ('immutable_update','immutable_delete')"
            ).scalar()
            == 2
        )


def copy_db(source, target):
    from contextlib import closing

    if db.pg or not source.is_file():
        raise ValueError("Requires existing SQLite source")
    with closing(
        sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    ) as src:
        if (
            src.execute("pragma integrity_check").fetchone() != ("ok",)
            or not src.execute(
                "select count(*) from settings where id='epoch'"
            ).fetchone()[0]
        ):
            raise ValueError("Invalid backup")
        target.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(target)) as dest:
            src.backup(dest)
            if dest.execute("pragma integrity_check").fetchone() != ("ok",):
                raise ValueError("Invalid copy")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=["migrate", "check", "backup", "restore", "inventory", "trace"],
    )
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "inventory":
        print(db.json.dumps(db.inventory()))
        raise SystemExit(0)
    if args.action == "trace":
        cid = str(args.file)
        if not db.re.fullmatch("[a-f0-9]{32}", cid):
            parser.error("Supply a document correlation_id")
        with db.tx(False) as c:
            d = c.scalar(
                db.s.select(db.docs.c.payload).where(
                    db.docs.c.payload["correlation_id"].as_string() == cid
                )
            )
            if not d:
                raise SystemExit("Document missing in this database")
            print(
                db.json.dumps(
                    {
                        k: d[k]
                        for k in (
                            "correlation_id",
                            "file_sha256",
                            "version",
                            "status",
                            "steps",
                            "model_version",
                            "fallback_reason",
                        )
                    }
                )
            )
            for row in c.scalars(
                db.s.select(db.logs.c.payload)
                .where(db.logs.c.doc == d["id"])
                .order_by(db.logs.c.stamp)
            ):
                print(row["time"], row["event"], row["correlation_id"])
        raise SystemExit(0)
    if args.action in ("backup", "restore"):
        if db.pg or not args.file:
            parser.error("Specify SQLite snapshot path")
        current = Path(db.engine.url.database)
        copy_db(
            *((current, args.file) if args.action == "backup" else (args.file, current))
        )
    if args.action == "migrate":
        db.migrate()
    if not schema_ok():
        raise SystemExit("Schema check failed")
    print("Schema OK")
