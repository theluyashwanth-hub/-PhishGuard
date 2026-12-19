import json
import os
import sys
import threading
import time
import traceback
import webbrowser
from urllib.request import build_opener, ProxyHandler

URL = "http://127.0.0.1:18764/"
local = build_opener(ProxyHandler({}))

def ready():
    try:
        with local.open(URL + "health",timeout=1) as response:
            data = json.load(response)
            return data.get("service") == "PhishGuard" and data.get("ready") is True
    except (OSError,ValueError,AttributeError):
        return False

def announce():
    print("READY - Both models loaded. Keep this window open.",flush=True)
    print("Open " + URL + " in the browser with PhishGuard installed.",flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(URL)

def monitor():
    while not ready():
        time.sleep(1)
    announce()

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print("Python:",sys.executable,flush=True)
    if ready():
        print("PhishGuard is already running in another window.")
        announce()
        sys.exit(0)
    print("Loading two local models. Please wait for READY...",flush=True)
    with open("startup.log","w",encoding="utf-8",buffering=1) as log:
        sys.stderr = log
        try:
            import uvicorn
            threading.Thread(target=monitor,daemon=True).start()
            uvicorn.run("main:app",host="127.0.0.1",port=18764,access_log=False)
        except Exception:
            traceback.print_exc()
            sys.exit(1)
        finally:
            sys.stderr=sys.__stderr__
