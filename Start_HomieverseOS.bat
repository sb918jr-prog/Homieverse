

@echo off
title HOMIEVERSE OS — DIAGNOSTIC MODE (PIPELINE TRACE)
echo =====================================================
echo   HOMIEVERSE OS — DIAGNOSTIC MODE (PIPELINE TRACE)
echo =====================================================
echo.

REM --- ROOT PATHS ---
set ROOT=F:\HomieverseAI\JarvisProject
set CORE=%ROOT%\core
set DASH=%ROOT%\dashboard
set BOTS=%ROOT%\bots
set ORCH=%ROOT%\orchestrator

REM --- LOG DIRECTORY ---
set LOGDIR=%ROOT%\diagnostics
if not exist "%LOGDIR%" mkdir "%LOGDIR%"

REM --- TIMESTAMP ---
for /f "tokens=1-4 delims=/ " %%a in ("%date%") do (
    set MM=%%a
    set DD=%%b
    set YYYY=%%c
)
set TS=%YYYY%-%MM%-%DD%_%time:~0,2%%time:~3,2%%time:~6,2%
set TS=%TS: =0%

set TRACE=%LOGDIR%\%TS%\pipeline_trace.log

echo Logs will be stored in:
echo   %TRACE%
echo.

mkdir "%LOGDIR%\%TS%"


REM =====================================================
REM 1) CORE SERVICES (PIPELINE TRACE)
REM =====================================================

echo [CORE] Starting WebSocket Server...
start "" cmd /c "cd %CORE% && python websocket_server.py >> \"%TRACE%\" 2>&1"

echo [CORE] Starting Orchestrator...
start "" cmd /c "cd %ORCH% && python main.py >> \"%TRACE%\" 2>&1"

echo [CORE] Starting HUD Server...
start "" cmd /c "cd %DASH% && python hud_server.py >> \"%TRACE%\" 2>&1"

echo [CORE] Opening HUD in browser...
start "" http://localhost:5000
echo.


REM =====================================================
REM 2) SELF‑HEALING BOT LAUNCHER
REM =====================================================

(
echo :launch_bot
echo   set BOTNAME=%%1
echo   set BOTPATH=%%2
echo.
echo   echo [SELF‑HEAL] Starting !BOTNAME!... >> "%TRACE%"
echo   python "!BOTPATH!" >> "%TRACE%" 2>&1
echo.
echo   echo [SELF‑HEAL] !BOTNAME! crashed or exited. Restarting in 3 seconds... >> "%TRACE%"
echo   timeout /t 3 >nul
echo   goto launch_bot
) > "%ROOT%\launch_bot_loop.bat"


REM =====================================================
REM 3) START CRITICAL BOT TRIO (SELF‑HEALING + TRACE)
REM =====================================================

echo [CRITICAL] Starting architect...
start "" cmd /c "%ROOT%\launch_bot_loop.bat architect \"%BOTS%\architect\main.py\""

echo [CRITICAL] Starting commander...
start "" cmd /c "%ROOT%\launch_bot_loop.bat commander \"%BOTS%\commander\main.py\""

echo [CRITICAL] Starting planner...
start "" cmd /c "%ROOT%\launch_bot_loop.bat planner \"%BOTS%\planner\main.py\""
echo.


REM =====================================================
REM 4) START REMAINING BOTS (SELF‑HEALING + TRACE)
REM =====================================================

echo [BOTS] Launching secondary bots silently...

for %%B in (
    automation
    autonomy
    debugger
    deployment
    engineer
    evaluator
    forecaster
    guardian
    historian
    librarian
    memory
    negotiator
    security
    simulation
    strategist
    synthesizer
    ui
    api
) do (
    echo   Starting %%B...
    start "" cmd /c "%ROOT%\launch_bot_loop.bat %%B \"%BOTS%\%%B\main.py\""
)

echo.


REM =====================================================
REM 5) AUTO‑TEST INJECTION
REM =====================================================

echo [AUTO‑TEST] Waiting 5 seconds for system to stabilize...
timeout /t 5 >nul

echo [AUTO‑TEST] Sending test command to Commander...
start "" cmd /c "cd %CORE% && python send_test_command.py >> \"%TRACE%\" 2>&1"

echo.


REM =====================================================
REM 6) DIAGNOSTIC SUMMARY
REM =====================================================

echo =====================================================
echo   DIAGNOSTIC MODE (PIPELINE TRACE) ACTIVE
echo -----------------------------------------------------
echo  • All bots running in self‑healing loops.
echo  • Auto‑test command injected.
echo  • FULL PIPELINE TRACE stored in:
echo        %TRACE%
echo.
echo  • This file contains:
echo        - WebSocket server events
echo        - Bot registrations
echo        - Commander routing
echo        - Planner plan generation
echo        - Architect execution batches
echo        - Synthesizer summary
echo        - Auto‑test results
echo        - Crash/restart cycles
echo -----------------------------------------------------
echo =====================================================
echo.
pause
