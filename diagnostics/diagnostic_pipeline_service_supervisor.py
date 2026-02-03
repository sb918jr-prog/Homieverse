import time
import win32service
import win32serviceutil
import win32api
import win32con

SERVICE_NAME = "HomieverseDiagnosticDaemon"
CHECK_INTERVAL_SECONDS = 5


def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def get_service_status():
    try:
        status = win32serviceutil.QueryServiceStatus(SERVICE_NAME)
        # status[1] is current state
        return status[1]
    except Exception:
        return None


def restart_service():
    log("Attempting restart...")
    try:
        win32serviceutil.RestartService(SERVICE_NAME)
        log("Service restart command issued.")
    except Exception:
        log("Restart failed, attempting StartService...")
        try:
            win32serviceutil.StartService(SERVICE_NAME)
            log("Service start command issued.")
        except Exception as e:
            log(f"Unable to start service: {e}")


def main():
    log("===========================================================")
    log(" HOMIEVERSE OS — DIAGNOSTIC SERVICE SUPERVISOR (Python/WMI)")
    log("===========================================================")
    log(f"Monitoring service: {SERVICE_NAME}")
    log(f"Check interval: {CHECK_INTERVAL_SECONDS} seconds")
    log("Press Ctrl+C to stop.\n")

    while True:
        state = get_service_status()

        if state is None:
            log("Service not installed or inaccessible.")
        else:
            if state == win32service.SERVICE_RUNNING:
                log("Service running.")
            else:
                log(f"Service in non-running state ({state}) — triggering recovery.")
                restart_service()

        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Supervisor stopped by user.")
        try:
            win32api.SetConsoleCtrlHandler(None, True)
        except Exception:
            pass
