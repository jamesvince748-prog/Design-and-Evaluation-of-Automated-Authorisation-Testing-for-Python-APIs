"""Start one loopback worker. The --open flag launches the default browser."""

import argparse
import threading
import webbrowser

import uvicorn

from .app import make_workspace
from .domain import ROOT

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--open", action="store_true")
    opts = p.parse_args()
    app = make_workspace(ROOT / ".lab" / "workspace.sqlite")
    if opts.open:
        threading.Timer(
            1.2, lambda: webbrowser.open(f"http://127.0.0.1:{opts.port}/")
        ).start()
    uvicorn.run(app, host="127.0.0.1", port=opts.port, access_log=False)
