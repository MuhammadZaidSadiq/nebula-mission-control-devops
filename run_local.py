"""Run Nebula Mission Control directly on a PC, without Docker.

Local mode serves the same frontend and Flask backend, but uses a local
SQLite file instead of MySQL. The EC2/Docker deployment still uses Nginx,
Flask and MySQL as separate tiers.
"""

from __future__ import annotations

import os
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"

os.environ["SKIP_GLOBAL_APP"] = "1"
sys.path.insert(0, str(BACKEND))

try:
    from flask import send_from_directory
    from app import create_app
except ModuleNotFoundError as exc:
    if exc.name == "flask":
        raise SystemExit(
            "Flask is not installed. Run:\n"
            "  py -m pip install -r requirements-local.txt\n"
            "then run this file again."
        ) from exc
    raise


app = create_app(
    {
        "DB_ENGINE": "sqlite",
        "SQLITE_PATH": str(ROOT / "nebula-local.db"),
        "SEED_DATA": "true",
    }
)


@app.get("/")
def index():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/styles.css")
def styles():
    return send_from_directory(FRONTEND, "styles.css")


@app.get("/app.js")
def script():
    return send_from_directory(FRONTEND, "app.js")


if __name__ == "__main__":
    url = "http://127.0.0.1:5000"
    print("\nNebula Mission Control is starting in local PC mode.")
    print(f"Open: {url}")
    print("Press Ctrl+C in this terminal to stop it.\n")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
