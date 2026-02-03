@echo off
title HomieverseOS Diagnostic Daemon Installer
color 0A

echo ===========================================================
echo   HOMIEVERSE OS — DIAGNOSTIC PIPELINE SERVICE INSTALLER
echo ===========================================================
echo.

set ROOT=F:\HomieverseAI\JarvisProject
set DIAG=%ROOT%\diagnostics
set DAEMON=%DIAG%\diagnostic_pipeline_daemon.py

REM --- Optional: activate virtual environment ---
REM call %ROOT%\venv\Scripts\activate

echo Installing Windows service...
python "%DAEMON%" install

echo.
echo Starting service...
python "%DAEMON%" start

echo.
echo ===========================================================
echo Service installed and started successfully.
echo Service Name: HomieverseDiagnosticDaemon
echo ===========================================================
echo.
echo To stop the service:
echo   python diagnostic_pipeline_daemon.py stop
echo.
echo To remove the service:
echo   python diagnostic_pipeline_daemon.py remove
echo.
pause
