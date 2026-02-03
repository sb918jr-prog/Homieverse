@echo off
title HomieverseOS Diagnostic Daemon Restart
color 0B

echo ===========================================================
echo   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE RESTARTER
echo ===========================================================
echo.

set ROOT=F:\HomieverseAI\JarvisProject
set DIAG=%ROOT%\diagnostics
set DAEMON=%DIAG%\diagnostic_pipeline_daemon.py

REM --- Optional: activate virtual environment ---
REM call %ROOT%\venv\Scripts\activate

echo Stopping service...
python "%DAEMON%" stop

echo.
echo Starting service...
python "%DAEMON%" start

echo.
echo ===========================================================
echo Service restarted successfully.
echo Service Name: HomieverseDiagnosticDaemon
echo ===========================================================
echo.

pause
