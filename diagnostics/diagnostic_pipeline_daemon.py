import win32serviceutil
import win32service
import win32event
import servicemanager
import subprocess
import time
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from datetime import datetime

ROOT = r"F:\HomieverseAI\JarvisProject"
DIAG = os.path.join(ROOT, "diagnostics")
TRACE = os.path.join(DIAG, "pipeline_trace.log")
PIPELINE = os.path.join(DIAG, "diagnostic_pipeline.py")


class TraceChangeHandler(FileSystemEventHandler):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.last_run = 0

    def on_modified(self, event):
        if event.src_path.lower() != TRACE.lower():
            return

        now = time.time()
        if now - self.last_run < 0.5:
            return
        self.last_run = now

        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        servicemanager.LogInfoMsg(f"[HomieverseOS] Change detected at {ts}, running diagnostics.")

        try:
            subprocess.run(["python", PIPELINE], cwd=DIAG, check=True)
            servicemanager.LogInfoMsg("[HomieverseOS] Diagnostics complete.")
        except subprocess.CalledProcessError as e:
            servicemanager.LogErrorMsg(f"[HomieverseOS] Diagnostic pipeline failed (exit {e.returncode}).")


class DiagnosticPipelineDaemon(win32serviceutil.ServiceFramework):
    _svc_name_ = "HomieverseDiagnosticDaemon"
    _svc_display_name_ = "HomieverseOS Diagnostic Pipeline Daemon"
    _svc_description_ = "Watches pipeline_trace.log and runs diagnostic_pipeline.py on changes."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.running = True

    def SvcStop(self):
        self.running = False
        win32event.SetEvent(self.stop_event)
        servicemanager.LogInfoMsg("[HomieverseOS] Diagnostic daemon stopping...")

    def SvcDoRun(self):
        servicemanager.LogInfoMsg("[HomieverseOS] Diagnostic daemon starting...")

        if not os.path.exists(TRACE):
            servicemanager.LogErrorMsg(f"[HomieverseOS] Missing pipeline_trace.log at {TRACE}")
            return

        event_handler = TraceChangeHandler(self)
        observer = Observer()
        observer.schedule(event_handler, DIAG, recursive=False)
        observer.start()

        # Initial run
        try:
            subprocess.run(["python", PIPELINE], cwd=DIAG)
            servicemanager.LogInfoMsg("[HomieverseOS] Initial diagnostics complete.")
        except Exception as e:
            servicemanager.LogErrorMsg(f"[HomieverseOS] Initial diagnostics failed: {e}")

        # Main loop
        while self.running:
            rc = win32event.WaitForSingleObject(self.stop_event, 1000)
            if rc == win32event.WAIT_OBJECT_0:
                break

        observer.stop()
        observer.join()
        servicemanager.LogInfoMsg("[HomieverseOS] Diagnostic daemon stopped.")


if __name__ == "__main__":
    win32serviceutil.HandleCommandLine(DiagnosticPipelineDaemon)
