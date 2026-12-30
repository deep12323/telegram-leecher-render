import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BOT_DIR = "/content/Telegram-Leecher"
CREDS_PATH = os.path.join(BOT_DIR, "credentials.json")
SETTINGS_SRC = "/app/bot_settings.json"
SETTINGS_DST = "/content/bot_settings.json"

start_time = time.time()
state = {
    "status": "starting",
    "pid": None,
    "restarts": 0,
    "last_exit_code": None,
    "last_error": "",
}
bot_proc = None
stopping = False


def write_credentials() -> None:
    required = ["API_ID", "API_HASH", "BOT_TOKEN", "USER_ID", "DUMP_ID"]
    missing = [k for k in required if not os.environ.get(k, "").strip()]
    if missing:
        raise RuntimeError(f"Missing required env vars: {', '.join(missing)}")

    creds = {
        "API_ID": int(os.environ["API_ID"].strip()),
        "API_HASH": os.environ["API_HASH"].strip(),
        "BOT_TOKEN": os.environ["BOT_TOKEN"].strip(),
        "USER_ID": int(os.environ["USER_ID"].strip()),
        "DUMP_ID": int(os.environ["DUMP_ID"].strip()),
    }
    os.makedirs(BOT_DIR, exist_ok=True)
    with open(CREDS_PATH, "w", encoding="utf-8") as f:
        json.dump(creds, f)

    if os.path.exists(SETTINGS_SRC) and not os.path.exists(SETTINGS_DST):
        shutil.copy2(SETTINGS_SRC, SETTINGS_DST)


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        uptime = int(time.time() - start_time)
        payload = {
            "service": "telegram-leecher-render",
            "status": state["status"],
            "pid": state["pid"],
            "restarts": state["restarts"],
            "last_exit_code": state["last_exit_code"],
            "uptime_seconds": uptime,
        }
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def start_health_server() -> None:
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    print(f"[render] Health server listening on 0.0.0.0:{port}", flush=True)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()


def handle_signal(signum, _frame):
    global stopping, bot_proc
    stopping = True
    print(f"[render] Received signal {signum}, shutting down...", flush=True)
    if bot_proc and bot_proc.poll() is None:
        bot_proc.terminate()
    sys.exit(0)


def main() -> None:
    global bot_proc
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    start_health_server()
    write_credentials()

    while not stopping:
        print("[render] Starting Telegram-Leecher bot...", flush=True)
        state["status"] = "running"
        bot_proc = subprocess.Popen(
            [sys.executable, "-m", "colab_leecher"],
            cwd=BOT_DIR,
            stdout=sys.stdout,
            stderr=sys.stderr,
        )
        state["pid"] = bot_proc.pid
        rc = bot_proc.wait()
        state["last_exit_code"] = rc
        state["pid"] = None
        if stopping:
            break
        state["status"] = "restarting"
        state["restarts"] += 1
        print(f"[render] Bot exited with rc={rc}. Restarting in 5s...", flush=True)
        time.sleep(5)


if __name__ == "__main__":
    main()
