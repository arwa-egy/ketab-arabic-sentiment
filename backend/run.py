"""
run.py - starts KETAB (used by start.bat, works on any OS).

 * picks a free port (default 8000, set KETAB_PORT to change it)
 * if a KETAB server is already running there, just opens it in the browser
 * records its PID/port in .ketab_run/ so stop.bat can stop exactly this process
 * opens the browser once the model has finished loading
"""

import atexit
import json
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")      # hide TensorFlow info spam
BACKEND_DIR = Path(__file__).resolve().parent
ROOT = BACKEND_DIR.parent
RUN_DIR = ROOT / ".ketab_run"
HOST = "127.0.0.1"
START_PORT = int(os.environ.get("KETAB_PORT", "8000"))


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((HOST, port)) != 0


def health(port: int):
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/health", timeout=2) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as exc:
        body = getattr(exc, "read", None)          # 503 still carries a JSON body
        if body:
            try:
                return json.loads(body().decode("utf-8"))
            except Exception:
                pass
        return None


def open_when_ready(port: int) -> None:
    url = f"http://{HOST}:{port}/"
    deadline = time.time() + 300
    while time.time() < deadline:
        h = health(port)
        if h and h.get("model_loaded"):
            print(f"\n  KETAB is ready  ->  {url}\n  (press Ctrl+C or run stop.bat to quit)\n", flush=True)
            if os.environ.get("KETAB_OPEN_BROWSER", "1") != "0":
                webbrowser.open(url)
            return
        if h and h.get("status") == "error":
            print("\n  The model failed to load - see the error above.\n", flush=True)
            return
        time.sleep(1)


def cleanup() -> None:
    for name in ("server.pid", "server.port"):
        try:
            (RUN_DIR / name).unlink()
        except OSError:
            pass


def main() -> int:
    port = None
    for candidate in range(START_PORT, START_PORT + 11):
        if port_is_free(candidate):
            port = candidate
            break
        h = health(candidate)
        if h and h.get("service") == "ketab":
            print(f"\n  KETAB is already running at http://{HOST}:{candidate}/ - opening it.\n")
            if os.environ.get("KETAB_OPEN_BROWSER", "1") != "0":
                webbrowser.open(f"http://{HOST}:{candidate}/")
            return 0
    if port is None:
        print(f"ERROR: ports {START_PORT}-{START_PORT + 10} are all in use.")
        return 1

    RUN_DIR.mkdir(exist_ok=True)
    (RUN_DIR / "server.pid").write_text(str(os.getpid()), encoding="ascii")
    (RUN_DIR / "server.port").write_text(str(port), encoding="ascii")
    atexit.register(cleanup)

    sys.path.insert(0, str(BACKEND_DIR))
    print(f"  Starting KETAB on port {port} - loading the LSTM model, please wait...", flush=True)
    threading.Thread(target=open_when_ready, args=(port,), daemon=True).start()

    import uvicorn
    from app import app
    uvicorn.run(app, host=HOST, port=port, log_level="info")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
