import time
import subprocess
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from datetime import datetime

ROOT = r"F:\HomieverseAI\JarvisProject"
DIAG = os.path.join(ROOT, "diagnostics")
TRACE = os.path.join(DIAG, "pipeline_trace.log")
PIPELINE = os.path.join(DIAG, "diagnostic_pipeline.py")

class TraceChangeHandler(FileSystemEventHandler):
    def __init__(self):
        super().__init__()
        self.last_run = 0

    def on_modified(self, event):
        if event.src_path.lower() == TRACE.lower():
            now = time.time()
            # Debounce: ignore duplicate events within 0.5s
            if now - self.last_run < 0.5:
                return
            self.last_run = now

            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n>>> [{ts}] Change detected — running diagnostics...\n")

            try:
                subprocess.run(["python", PIPELINE], cwd=DIAG, check=True)
                print(">>> Diagnostics complete.\n")
            except subprocess.CalledProcessError as e:
                print(f"[ERROR] Diagnostic pipeline failed (exit {e.returncode}).\n")

def main():
    print("\n===========================================================")
    print("   HOMIEVERSE OS — LIVE DIAGNOSTIC WATCHER (Python/Watchdog)")
    print("===========================================================\n")
    print(f"Watching:\n  {TRACE}\n")

    if not os.path.exists(TRACE):
        print(f"[FATAL] pipeline_trace.log not found at:\n  {TRACE}")
        return

    event_handler = TraceChangeHandler()
    observer = Observer()
    observer.schedule(event_handler, DIAG, recursive=False)
    observer.start()

    # Initial run
    print(">>> Initial run — generating diagnostics...\n")
    subprocess.run(["python", PIPELINE], cwd=DIAG)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()

if __name__ == "__main__":
    main()
