"""Run the local OpsFlow demo and open only the server we just started."""
import os
from pathlib import Path
import socket
import threading
import time
import webbrowser


def main():
    os.chdir(Path(__file__).resolve().parent)
    os.environ.setdefault("ENABLE_RESET_ENDPOINT", "true")
    os.environ.update(
        MODE="demo", DEMO_MODE="true", DEMO_AI="0", DATA_DIR="demo-data",
        DATABASE_URL="sqlite:///demo-data/ops.db", S3_ENDPOINT="", PROVIDER="local",
        HOSTED="false", CORS_ORIGINS="",
    )
    import uvicorn
    from api import app

    host = "127.0.0.1"
    with socket.socket() as listener:
        try:
            listener.bind((host, 8091))
        except OSError:
            listener.bind((host, 0))
        port = listener.getsockname()[1]
        url = f"http://{host}:{port}/"
        server = uvicorn.Server(uvicorn.Config(app, host=host, port=port,access_log=False))

        def open_when_ready():
            while not server.started:
                if server.should_exit:
                    return
                time.sleep(0.1)
            print(f"OpsFlow is ready. Open {url} and keep this window open.", flush=True)
            if os.getenv("OPSFLOW_NO_BROWSER") != "1":
                webbrowser.open(url)

        threading.Thread(target=open_when_ready, daemon=True).start()
        server.run(sockets=[listener])
        if not server.started:
            raise SystemExit("OpsFlow did not start. See the error above.")


if __name__ == "__main__":
    main()
