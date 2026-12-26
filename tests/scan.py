"""Check tracked paths and common credential formats without printing the matches."""

import re, subprocess
from pathlib import Path

banned = re.compile(
    r"(^|/)(node_modules|\.venv|uploads|storage|secrets|__pycache__|demo-data|data)/|\.(?:db|pem|key|sqlite3?|pyc)$|(^|/)\.env(?!\.example$)"
)
secret = re.compile(
    rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36}|AIza[0-9A-Za-z_-]{35}|AKIA[A-Z0-9]{16}"
)
for name in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"):
    if not name or not Path(name).is_file():
        continue
    if banned.search(name) or secret.search(Path(name).read_bytes()):
        raise SystemExit("Review sensitive path: " + name)
print("Tracked paths and common credential formats checked")
