"""Real IMAP and SMTP client conversations with disposable loopback TLS peers."""

import subprocess, os, ssl, socketserver, threading, secrets
from contextlib import contextmanager
from email.message import EmailMessage
import pytest, worker, api, db
from fastapi.testclient import TestClient


@contextmanager
def peer(context, handler):
    class Service(socketserver.StreamRequestHandler):
        def handle(self):
            handler(self.rfile, self.wfile)

    with socketserver.TCPServer(("127.0.0.1", 0), Service) as srv:
        srv.socket = context.wrap_socket(srv.socket, server_side=True)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            yield str(srv.server_address[1])
        finally:
            srv.shutdown()
            th.join()


def test_tls_mail(monkeypatch, tmp_path):
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            key,
            "-out",
            cert,
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
            "-days",
            "1",
        ],
        check=True,
        capture_output=True,
    )
    monkeypatch.setenv("SSL_CERT_FILE", str(cert))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    received = []
    message = EmailMessage()
    for name in ("demo.pdf", "second.pdf", "skip.txt"):
        message.add_attachment(
            b"%PDF-" + name.encode(),
            maintype="application",
            subtype="pdf",
            filename=name,
        )
    raw = message.as_bytes()

    def inbox(r, w):
        w.write(b"* OK local sandbox\r\n")
        while line := r.readline():
            tag, cmd, *args = line.split()
            if cmd == b"CAPABILITY":
                w.write(b"* CAPABILITY IMAP4rev1\r\n")
            if cmd == b"EXAMINE":
                w.write(b"* 1 EXISTS\r\n* OK [UIDVALIDITY 30001] valid\r\n")
            if cmd == b"UID" and args[0].upper() == b"SEARCH":
                w.write(b"* SEARCH 77\r\n")
            if cmd == b"UID" and args[0].upper() == b"FETCH":
                w.write(
                    b"* 1 FETCH (UID 77 BODY[] {"
                    + str(len(raw)).encode()
                    + b"}\r\n"
                    + raw
                    + b")\r\n"
                )
            if cmd == b"LOGOUT":
                w.write(b"* BYE closed\r\n")
                return
            w.write(tag + b" OK complete\r\n")

    def smtp(r, w):
        w.write(b"220 localhost\r\n")
        while line := r.readline():
            cmd = line.split()[0].upper()
            if cmd == b"EHLO":
                w.write(b"250-localhost\r\n250 AUTH PLAIN\r\n")
            elif cmd == b"AUTH":
                w.write(b"235 ok\r\n")
            elif cmd == b"QUIT":
                w.write(b"221 bye\r\n")
                return
            else:
                if cmd == b"DATA":
                    w.write(b"354 send\r\n")
                    received.append(b"".join(iter(r.readline, b".\r\n")))
                w.write(b"250 accepted\r\n")

    with (
        TestClient(api.app) as c,
        peer(ctx, inbox) as imap_port,
        peer(ctx, smtp) as smtp_port,
    ):
        for prefix, port in [("IMAP", imap_port), ("SMTP", smtp_port)]:
            monkeypatch.setenv(prefix + "_HOST", "127.0.0.1")
            monkeypatch.setenv(prefix + "_PORT", port)
            for k in ["USER", "PASS"]:
                monkeypatch.setenv(prefix + "_" + k, secrets.token_hex())
        worker.poll()
        worker.poll()
        with db.tx(False) as conn:
            assert any(
                j.get("accepted") == 2 and j["skipped"] == 1
                for j in conn.scalars(db.s.select(db.jobs.c.payload))
            )
        d = c.post("/api/v1/simulate").json()
        path = "/api/v1/documents/" + d["id"]
        mail = c.post(
            path + "/decision", json={"decision": "approved", "version": 1}
        ).json()["mail"]
        mail.pop("status")
        monkeypatch.setattr(api, "demo", False)
        monkeypatch.setenv("REVIEWER_KEY", secrets.token_hex(32))
        monkeypatch.setenv("SMTP_FROM", "sender@example.invalid")
        monkeypatch.setenv("ALLOW_SMTP_SEND", "1")
        monkeypatch.setenv("SMTP_SANDBOX_RECIPIENT", mail["recipient"])

        def send(action, v):
            return c.post(
                path + "/mail",
                headers={"X-API-Key": os.environ["REVIEWER_KEY"]},
                json=dict(mail, version=v, action=action),
            )

        assert send("dry-run", 2).status_code == 200 and not received
        assert send("send", 3).json()["mail"]["status"] == "Sent"
        assert send("send", 4).status_code == 409 and len(received) == 1
