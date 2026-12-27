"""Deployment configuration shared by the API, worker and migrations."""
import os
import re
from urllib.parse import urlsplit


def flag(name, default=False):
    raw = os.getenv(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value not in ("true", "false", "1", "0"):
        raise RuntimeError(f"{name} must be true or false")
    return value in ("true", "1")


def demo_mode():
    legacy = os.getenv("MODE") or None
    if legacy not in (None, "demo", "production"):
        raise RuntimeError("MODE must be demo or production")
    enabled = flag("DEMO_MODE", legacy != "production")
    if legacy and enabled != (legacy == "demo"):
        raise RuntimeError("MODE conflicts with DEMO_MODE")
    return enabled


def allowed_origins():
    origins = []
    for item in os.getenv("CORS_ORIGINS", "").split(","):
        origin = item.strip().removesuffix("/")
        if not origin:
            continue
        parsed = urlsplit(origin)
        if (
            not parsed.hostname
            or origin != f"{parsed.scheme}://{parsed.netloc}"
            or not re.fullmatch(r"[A-Za-z0-9.-]+(:[0-9]+)?", parsed.netloc)
            or parsed.port == 0
            or not (
                parsed.scheme == "https"
                or (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1"))
            )
        ):
            raise RuntimeError("CORS_ORIGINS requires exact HTTPS origins without paths")
        origins.append(origin)
    return tuple(origins)


def database_url(default, hosted):
    value = os.getenv("DATABASE_URL", "").strip()
    if not value and not hosted:
        return default
    value = re.sub(r"^postgres(?:ql)?://", "postgresql+psycopg://", value)
    if hosted and not value.startswith("postgresql+psycopg://"):
        raise RuntimeError("Hosted mode requires a PostgreSQL DATABASE_URL")
    return value


origins = allowed_origins()
hosted = flag("HOSTED") or bool(origins) or any(
    os.getenv(key) for key in ("RENDER", "RAILWAY_ENVIRONMENT_ID", "FLY_APP_NAME")
)
