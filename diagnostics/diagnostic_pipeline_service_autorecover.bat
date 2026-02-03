@echo off
title HomieverseOS Diagnostic Service Auto-Recover
color 0E

set SERVICE=HomieverseDiagnosticDaemon

echo ===========================================================
echo   HOMIEVERSE OS — DIAGNOSTIC SERVICE AUTO-RECOVERY DAEMON
echo ===========================================================
echo Monitoring service: %SERVICE%
echo Check interval: 5 seconds
echo Press Ctrl+C to stop.
echo.

:loop
    rem Query service state
    for /f "tokens=3" %%A in ('sc query "%SERVICE%" ^| findstr /i "STATE"') do set STATE=%%A

    if "%STATE%"=="RUNNING" (
        echo [OK] Service running.
    ) else (
        echo [WARN] Service not running (state=%STATE%). Attempting restart...
        sc start "%SERVICE%"
        echo [INFO] Restart command issued.
    )

    timeout /t 5 >nul
goto loop
