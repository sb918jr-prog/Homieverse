@echo off
title HomieverseOS Diagnostic Daemon Repair
color 0E

echo ===========================================================
echo   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE REPAIR
echo ===========================================================
echo.

set ROOT=F:\HomieverseAI\JarvisProject
set DIAG=%ROOT%\diagnostics
set DAEMON=%DIAG%\diagnostic_pipeline_daemon.py

REM --- Optional: activate virtual environment ---
REM call %ROOT%\venv\Scripts\activate

echo Attempting to stop service (if running)...
python "%DAEMON%" stop

echo.
echo Attempting to remove service (if installed)...
python "%DAEMON%" remove

echo.
echo Reinstalling service...
python "%DAEMON%" install

echo.
echo Starting service...
python "%DAEMON%" start

echo.
echo ===========================================================
echo Service repair complete.
echo Service Name: HomieverseDiagnosticDaemon
echo ===========================================================
echo.

pause
