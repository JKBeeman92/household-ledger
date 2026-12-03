"""Retake the README's screenshots from the sample household, so they can be regenerated and never drift by hand.

    DATABASE_URL=postgresql://ledger:ledger@localhost:5432/<an empty throwaway database> python docs/img/capture.py

Starts the app on the sample household (examples/sample-household) on a local port with sign-in off, waits for the first build,
and has docs/img/capture.js (node with playwright, as the browser tests use) write the PNGs beside this file. The sample ends in
June 2026, so "today" is pinned to July 2026 for the missing-months check: the pictures show a household that is up to date,
whenever they are taken. Nothing in the pictures is real: every figure in the sample is invented.
"""
import datetime, json, os, pathlib, subprocess, sys, threading, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "examples" / "sample-household"
PORT = int(os.environ.get("CAPTURE_PORT", "8019"))

if not os.environ.get("DATABASE_URL"):
    sys.exit("set DATABASE_URL to an empty throwaway database (seeding only happens into empty tables)")
os.environ.update(AUTH_DISABLED="true", BASE_URL=f"http://localhost:{PORT}", SESSION_SECRET=os.urandom(32).hex(),
                  SEED_DIR=str(SAMPLE), IMPORT_DIR=str(SAMPLE))
sys.path.insert(0, str(ROOT))

import uvicorn                      # noqa: E402  (the environment above must be set before the app is imported)
from app import stale               # noqa: E402
from app.main import app            # noqa: E402

stale.today = lambda: datetime.date(2026, 7, 15)
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, proxy_headers=False, access_log=False, log_level="warning"))
threading.Thread(target=server.run, daemon=True).start()

url = f"http://localhost:{PORT}"
for _ in range(180):                # the first build loads 18 months; a few seconds on a laptop
    try:
        if json.load(urllib.request.urlopen(url + "/api/status", timeout=2)).get("months"):
            break
    except OSError:
        pass
    time.sleep(1)
else:
    sys.exit("the app did not finish its first build in three minutes")
code = subprocess.run(["node", str(pathlib.Path(__file__).with_name("capture.js")), url, str(pathlib.Path(__file__).parent)]).returncode
server.should_exit = True
sys.exit(code)
