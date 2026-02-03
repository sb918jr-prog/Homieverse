@echo off
title HomieverseOS Live Diagnostic Watcher
color 0A

set ROOT=F:\HomieverseAI\JarvisProject
set DIAG=%ROOT%\diagnostics
set TRACE=%DIAG%\pipeline_trace.log
set PIPELINE=%DIAG%\diagnostic_pipeline.py

echo ===========================================================
echo   HOMIEVERSE OS — LIVE DIAGNOSTIC WATCHER (Batch Version)
echo ===========================================================
echo Watching:
echo   %TRACE%
echo.

if not exist "%TRACE%" (
    echo [FATAL] pipeline_trace.log not found.
    pause
    exit /b 1
)

for %%F in ("%TRACE%") do set LASTWRITE=%%~tF

:watchloop
    for %%F in ("%TRACE%") do set CURWRITE=%%~tF

    if not "%CURWRITE%"=="%LASTWRITE%" (
        echo.
        echo >>> Change detected at %CURWRITE% — running diagnostics...
        echo.

        python "%PIPELINE%"

        echo.
        echo >>> Diagnostics complete.
        echo.

        set LASTWRITE=%CURWRITE%
    )

    timeout /t 1 >nul
goto watchloop
