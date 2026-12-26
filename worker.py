"""Poll a dedicated inbox. Retry by UID, then park failures for operator replay."""

import ssl, json
import imaplib, email, email.policy, os, time, pathlib, hashlib
from api import tx, log, get, put, jobs, receive, mirror, root, demo, config, now


def poll():
    with imaplib.IMAP4_SSL(
        os.environ["IMAP_HOST"],
        port=int(os.getenv("IMAP_PORT", "993")),
        ssl_context=ssl.create_default_context(),
        timeout=15,
    ) as client:
        client.login(os.environ["IMAP_USER"], os.environ["IMAP_PASS"])
        if client.select("INBOX", readonly=True)[0] != "OK":
            raise ValueError("Inbox unavailable")
        epoch = client.response("UIDVALIDITY")[1][0]
        if not epoch or not epoch.isdigit():
            raise ValueError("Missing UIDVALIDITY")
        code, records = client.uid("search", None, "UNSEEN SMALLER 7400000")
        if code != "OK":
            raise ValueError()
        for uid in records[0].split():
            key = hashlib.sha256(epoch + b":" + uid).hexdigest()
            with tx(False) as c:
                job = get(c, jobs, key) or dict(attempts=0, state="pending")
            if job["state"] != "pending":
                continue
            try:
                code, msg = client.uid("fetch", uid, "(BODY.PEEK[])")
                if code != "OK" or not msg or not isinstance(msg[0], tuple):
                    raise ValueError("Fetch failed")
                mail = email.message_from_bytes(msg[0][1], policy=email.policy.default)
                job.update(accepted=0, skipped=0)
                for n, a in enumerate(mail.iter_attachments()):
                    name = a.get_filename() or ""
                    if name.lower().endswith((".pdf", ".png", ".jpg")):
                        receive(
                            name, a.get_payload(decode=True), "IMAP", key + "-" + str(n)
                        )
                        job["accepted"] += 1
                    else:
                        job["skipped"] += 1
                job["state"] = "done"
            except Exception:
                job["attempts"] += 1
                if job["attempts"] >= 3:
                    job["state"] = "dead-letter"
            with tx() as c:
                put(c, jobs, key, job)
                if job["state"] == "done":
                    log(
                        c,
                        {"correlation_id": key[:32]},
                        "Mailbox processed",
                        job=key,
                        **job,
                    )
                else:
                    log(
                        c, {"correlation_id": key[:32]}, "Mailbox retry", job=key, **job
                    )


def tick():
    temp = root / "mirror.tmp"
    temp.write_bytes(mirror().encode("utf8"))
    temp.replace(root / "documents.csv")
    if not demo and os.getenv("ENABLE_IMAP") == "1" and os.getenv("IMAP_HOST"):
        poll()
    (root / "heartbeat").write_text(now())


if __name__ == "__main__":
    config()
    while True:
        try:
            tick()
        except Exception as exc:
            print(
                json.dumps(
                    dict(event="worker_error", category=type(exc).__name__, time=now())
                ),
                flush=True,
            )
        time.sleep(max(10, int(os.getenv("POLL_SECONDS", "30"))))
