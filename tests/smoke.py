"""Use a private server and a fresh database. No resets against a user's demo."""

import os, socket, tempfile, threading, subprocess, sys, time
import uvicorn

with tempfile.TemporaryDirectory() as directory, socket.socket() as listener:
    os.environ.update(
        ENABLE_RESET_ENDPOINT="true",
        DEMO_MODE="true",
        HOSTED="false",
        CORS_ORIGINS="",
        MODE="demo",
        DATA_DIR=directory,
        PROVIDER="local",
        LOCAL_EXTRACT="1" if os.environ.get("RECORD_DEMO") == "1" else "0",
        DEMO_AI="0",
        S3_ENDPOINT="",
        DATABASE_URL="sqlite:///" + directory + "/demo.db",
    )
    sys.path.insert(0, os.getcwd())
    import api

    listener.bind(("127.0.0.1", 0))
    os.environ["BASE_URL"] = "http://127.0.0.1:" + str(listener.getsockname()[1])
    server = uvicorn.Server(uvicorn.Config(api.app, access_log=False))
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [listener]}, daemon=True
    )
    thread.start()
    try:
        for _ in range(300):
            if server.started:
                break
            time.sleep(0.1)
        assert server.started
        subprocess.run(
            [
                sys.executable,
                "tests/record.py"
                if os.environ.get("RECORD_DEMO") == "1"
                else "tests/browser.py",
            ],
            check=True,
        )
    finally:
        server.should_exit = True
        thread.join(10)
        api.engine.dispose()
