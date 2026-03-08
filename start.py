"""
Zenith Email Auto-Resolution Engine — Automated Launcher
=========================================================
Starts everything in the correct order:
  1. NLP Engine API (main.py) — waits until healthy
  2. Email Engine (email_engine.py) — background polling loop
  3. Frontend Dashboard (http.server :3000) — serves the UI
  4. Opens Chrome automatically

Usage:  python start.py
"""
import subprocess
import sys
import time
import os
import webbrowser
import requests

BASE = os.path.dirname(os.path.abspath(__file__))
FRONTEND = os.path.join(BASE, "frontend")
API_URL  = "http://localhost:8000/health"
DASH_URL = "http://localhost:3000"


def log(msg):
    ts = time.strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


def wait_for_api(timeout=120):
    log("Waiting for NLP Engine to become ready...")
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(API_URL, timeout=3)
            if r.status_code == 200:
                log(f"NLP Engine ONLINE - {r.json().get('engine', 'ok')}")
                return True
        except Exception:
            pass
        time.sleep(2)
    log("ERROR: NLP Engine did not start within timeout.")
    return False


def main():
    print()
    print("=" * 60)
    print("   Zenith Email Auto-Resolution Engine v13.0")
    print("   Automated Startup Sequence")
    print("=" * 60)
    print()

    # ── Step 1: NLP Engine Backend ──────────────────────────────────
    log("Starting NLP Engine API (main.py)...")
    backend = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=BASE,
        stdout=open("backend_v13.log", "a"),
        stderr=open("backend_v13_err.log", "a"),
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
    )
    log(f"  PID: {backend.pid}")

    # ── Step 2: Wait until healthy ──────────────────────────────────
    if not wait_for_api():
        log("Fatal: Cannot start without NLP Engine. Aborting.")
        backend.terminate()
        sys.exit(1)

    # ── Step 3: Email Engine ─────────────────────────────────────────
    log("Starting Email Auto-Resolution Engine (email_engine.py)...")
    email_proc = subprocess.Popen(
        [sys.executable, "-u", "email_engine.py"],
        cwd=BASE,
        # No redirect — logs go to console in same window
    )
    log(f"  PID: {email_proc.pid}")

    # ── Step 4: Frontend Dashboard ───────────────────────────────────
    log("Starting Command Center dashboard on :3000 ...")
    frontend = subprocess.Popen(
        [sys.executable, "-m", "http.server", "3000"],
        cwd=FRONTEND,
        stdout=open("frontend_v13.log", "a"),
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
    )
    log(f"  PID: {frontend.pid}")
    time.sleep(2)

    # ── Step 5: Open Chrome ──────────────────────────────────────────
    log(f"Opening Chrome -> {DASH_URL}")
    webbrowser.open(DASH_URL)

    print()
    print("=" * 60)
    print("  ALL SYSTEMS ACTIVE")
    print(f"  Dashboard : {DASH_URL}")
    print(f"  API       : http://localhost:8000")
    print(f"  Mode      : AUTO-REPLY ENABLED")
    print("  Press Ctrl+C to stop everything.")
    print("=" * 60)
    print()

    # ── Keep alive — forward email engine output ─────────────────────
    try:
        email_proc.wait()
    except KeyboardInterrupt:
        log("Shutting down all services...")
        for p in [backend, email_proc, frontend]:
            try: p.terminate()
            except: pass
        log("Done.")


if __name__ == "__main__":
    main()
