@echo off
title HomieverseOS - Full System Launch
echo ============================================
echo   HOMIEVERSE OS - FULL ENGINE STARTUP
echo ============================================
echo.

REM --- ROOT DIRECTORY ---
set ROOT=F:\HomieverseAI\JarvisProject\bots

REM --- FUNCTION TO START A BOT FOLDER ---
REM Each bot is assumed to have a main.py inside its folder
for %%B in (
    automation
    autonomy
    commander
    config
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
    planner
    security
    simulation
    strategist
    synthesizer
    ui
    utility_ops
    api
    architect
    archive
) do (
    echo Starting %%B...
    start "BOT - %%B" cmd /k "cd %ROOT%\%%B && python main.py"
)

echo.
echo ============================================
echo   ALL BOTS LAUNCHED
echo   HUD + ORCHESTRATOR MUST ALSO BE RUNNING
echo ============================================
echo.
pause
