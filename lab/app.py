"""Browser workspace. The demo DB is kept separate from isolated study fixtures."""

import json
import logging
import threading
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .domain import RULES, Case
from .fixture import harness
from .selectors import fixed
from .service import Store, make_api
from .study import FILES, latest, publish, read_json, run

ASSETS = Path(__file__).with_name("static")


def make_workspace(db):
    app = make_api(Store(db))
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
    app.mount("/static", StaticFiles(directory=ASSETS), name="static")
    lock = threading.Lock()
    status = {"state": "idle", "message": "Ready", "events": []}

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(ASSETS / "index.html")

    @app.get("/api/protocol")
    def protocol():
        return {
            "rules": RULES,
            "cases": [
                {"name": n, "input": c.model_dump(), "expected": s}
                for n, c, s in fixed()
            ],
        }

    @app.post("/api/check")
    def check(case: Case):
        with harness() as execute:
            return execute(case)

    @app.get("/api/study")
    def summary():
        path = latest()
        if not (path / "summary.json").exists():
            raise HTTPException(
                404, "No study available. Run python -m lab.study first."
            )
        return {
            **read_json(path / "summary.json"),
            "files": {k: (path / k).stat().st_size for k in FILES},
        }

    @app.get("/api/observations")
    def observations():
        with (latest() / "http.jsonl").open(encoding="utf-8") as f:
            return [json.loads(next(f)) for _ in range(36)]

    @app.get("/api/evidence/{filename}")
    def download(filename: str):
        if filename not in FILES:
            raise HTTPException(404, "Unknown export")
        return FileResponse(latest() / filename, filename=filename)

    def log(message):
        status["message"] = message
        status["events"].append(message)

    def worker():
        try:
            result = publish(lambda path: run(path, log))
            status.update(state="done", message=result["run_id"])
        except Exception:
            logging.exception("Study failed")
            status.update(
                state="error",
                message="Run stopped. See the server log. Previous evidence retained.",
            )

    @app.post("/api/study/run", status_code=202)
    def launch():
        with lock:
            if status["state"] == "running":
                raise HTTPException(409, "A study is already running")
            status.update(state="running", message="Starting", events=[])
            threading.Thread(target=worker, daemon=True).start()
        return {"state": "running"}

    @app.get("/api/study/status")
    def state():
        return dict(status, events=list(status["events"]))

    return app
