

import subprocess
import sys
import time
import os
import signal
import webbrowser

# ------------------------------------------------------------
# ABSOLUTE PROJECT ROOT (LOCKED)
# ------------------------------------------------------------
ROOT = r"F:\HomieverseAI\JarvisProject"
BOTS_DIR = os.path.join(ROOT, "bots")

SERVER_FILE = os.path.join(ROOT, "core", "websocket_server.py")
HUD_FILE = os.path.join(ROOT, "dashboard", "server.py")

# ------------------------------------------------------------
# HARD‑CODED PYTHON EXECUTABLE
# ------------------------------------------------------------
PYTHON = r"C:\Users\sb918\AppData\Local\Programs\Python\Python310\python.exe"
# ------------------------------------------------------------

DELAYED_BOTS = ["commander"]
processes = {}


def start_process(name, path):
    print(f"[LAUNCHER] Starting {name} -> {path}")

    proc = subprocess.Popen(
        [PYTHON, "-u", path],
        stdout=None,          # let child print directly
        stderr=None,          # let child print directly
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        cwd=ROOT
    )

    processes[name] = proc
    return proc


def start_server():
    if not os.path.exists(SERVER_FILE):
        print("[LAUNCHER] ERROR: websocket_server.py not found at:")
        print(SERVER_FILE)
        sys.exit(1)

    return start_process("server", SERVER_FILE)


def discover_bots():
    bots = []
    for entry in os.listdir(BOTS_DIR):
        full = os.path.join(BOTS_DIR, entry)
        main_file = os.path.join(full, "main.py")
        if os.path.isdir(full) and os.path.exists(main_file):
            bots.append((entry, main_file))
    return bots


def start_bots():
    bots = discover_bots()

    for name, path in bots:
        if name in DELAYED_BOTS:
            continue
        start_process(name, path)
        time.sleep(0.3)

    for name, path in bots:
        if name in DELAYED_BOTS:
            print("[LAUNCHER] Waiting before starting Commander...")
            time.sleep(2)
            start_process(name, path)


def start_hud():
    if not os.path.exists(HUD_FILE):
        print("[LAUNCHER] WARNING: HUD server.py not found, skipping HUD.")
        return

    print("[LAUNCHER] Starting HUD backend...")
    start_process("hud", HUD_FILE)

    time.sleep(2)

    url = "http://127.0.0.1:5000"
    print(f"[LAUNCHER] Opening HUD at {url}")
    webbrowser.open(url)


def monitor_processes():
    print("[LAUNCHER] Monitoring processes...")

    while True:
        for name, proc in list(processes.items()):
            if proc.poll() is not None:
                print(f"[LAUNCHER] {name} crashed. Restarting...")

                if name == "server":
                    path = SERVER_FILE
                elif name == "hud":
                    path = HUD_FILE
                else:
                    path = os.path.join(BOTS_DIR, name, "main.py")

                if os.path.exists(path):
                    new_proc = start_process(name, path)
                    processes[name] = new_proc
                else:
                    print(f"[LAUNCHER] Path for {name} not found, not restarting.")

        time.sleep(1)


def shutdown():
    print("\n[LAUNCHER] Shutting down...")

    for name, proc in processes.items():
        try:
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        except Exception:
            proc.kill()

    sys.exit(0)


if __name__ == "__main__":
    try:
        print(">>> JARVIS OS LAUNCHER STARTING <<<")

        start_server()
        time.sleep(1)

        start_bots()
        start_hud()

        monitor_processes()

    except KeyboardInterrupt:
        shutdown()
