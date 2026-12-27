import os, tempfile, secrets

os.environ.update(
    ENABLE_RESET_ENDPOINT="true",
    DEMO_MODE="true",
    HOSTED="false",
    CORS_ORIGINS="",
    PROVIDER="local",
    LOCAL_EXTRACT="0",
    DEMO_AI="0",
    ALLOW_SMTP_SEND="0",
    ENABLE_IMAP="0",
)
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["MODE"] = "demo"
os.environ["WEBHOOK_SECRET"] = secrets.token_hex(32)
os.environ.pop("S3_ENDPOINT", None)
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "sqlite:///" + os.environ["DATA_DIR"] + "/test.db"
)
