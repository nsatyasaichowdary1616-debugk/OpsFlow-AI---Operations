"""Opaque individual credentials and bounded, revocable in-process sessions."""

import hashlib, hmac, secrets, json, os, time, threading, re
from pathlib import Path
from getpass import getpass

sessions = {}
lock = threading.Lock()
roles = ("viewer", "operator", "reviewer", "admin")


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


def lookup(key):
    if not key:
        return None
    name = os.getenv("IDENTITY_FILE")
    if name:
        records = json.loads(Path(name).read_text())
        for user, row in records.items():
            if (
                re.fullmatch(r"[a-z][a-z0-9_-]{2,31}", user)
                and row["role"] in roles
                and hmac.compare_digest(row["digest"], key)
            ):
                return (user, row["role"])
    for role in roles:
        token = os.getenv(role.upper() + "_KEY")
        if token and hmac.compare_digest(digest(token), key):
            return (role, role)


def issue(key):
    subject = lookup(key)
    if not subject:
        return None
    token = secrets.token_urlsafe(32)
    with lock:
        for sid in list(sessions):
            if sessions[sid][0] <= time.monotonic():
                sessions.pop(sid)
        if len(sessions) >= 2048:
            return None
        sessions[digest(token)] = (
            time.monotonic() + min(3600, int(os.getenv("SESSION_SECONDS", "900"))),
            key,
            subject,
        )
    return token


def resolve(token, revoke=False):
    sid = digest(token)
    with lock:
        session = sessions.pop(sid, None) if revoke else sessions.get(sid)
    if session and session[0] > time.monotonic() and lookup(session[1]) == session[2]:
        return session[2]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("user", type=lambda s: s.lower())
    parser.add_argument("role", choices=roles + ("revoke",))
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]{2,31}", args.user):
        parser.error("Use a pseudonymous ID")
    path = Path(os.environ["IDENTITY_FILE"])
    records = json.loads(path.read_text()) if path.exists() else {}
    if args.role == "revoke":
        records.pop(args.user, None)
    else:
        key = getpass(
            "Random access token from a password manager, at least 32 characters: "
        )
        if (
            not key.isascii()
            or len(key) < 32
            or (path.exists() and lookup(digest(key)))
        ):
            parser.error("Use a unique random credential")
        records[args.user] = dict(role=args.role, digest=digest(key))
    tmp = path.with_suffix(".tmp")
    tmp.touch(mode=0o600, exist_ok=False)
    tmp.write_text(json.dumps(records))
    tmp.replace(path)
