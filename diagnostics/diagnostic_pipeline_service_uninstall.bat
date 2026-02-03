@echo off
title HomieverseOS Diagnostic Daemon Uninstaller
color 0C

echo ===========================================================
echo   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE UNINSTALLER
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
echo Removing service...
python "%DAEMON%" remove

echo.
echo ===========================================================
echo Service stopped and removed successfully.
echo Service Name: HomieverseDiagnosticDaemon
echo ===========================================================
echo.

pause
