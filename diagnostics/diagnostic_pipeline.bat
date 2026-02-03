@echo off
title HomieverseOS Diagnostic Pipeline
color 0A

echo ===========================================================
echo        HOMIEVERSE OS — DIAGNOSTIC PIPELINE RUNNER
echo ===========================================================
echo.

REM --- Set project root ---
set ROOT=F:\HomieverseAI\JarvisProject
set DIAG=%ROOT%\diagnostics

REM --- Optional: activate virtual environment ---
REM call %ROOT%\venv\Scripts\activate

echo Running full diagnostics...
echo.

cd /d "%DIAG%"

python diagnostic_pipeline.py

echo.
echo ===========================================================
echo Diagnostics complete.
echo Artifacts generated in:
echo   %DIAG%
echo ===========================================================
echo.

pause
