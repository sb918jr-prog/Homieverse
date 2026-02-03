@echo off
title HOMIEVERSE OS — FULL SWARM IGNITION

echo ============================================
echo        HOMIEVERSE OS — SWARM IGNITION
echo   (WebSocket → Orchestrator → HUD → Bots)
echo ============================================
echo.

set ROOT=F:\HomieverseAI\JarvisProject

REM --------------------------------------------
REM 1. WEBSOCKET SERVER
REM --------------------------------------------
echo Starting WebSocket Server...
start "WebSocket Server" cmd /k "cd /d %ROOT% && py websocket_server.py"
timeout /t 2 >nul

REM --------------------------------------------
REM 2. ORCHESTRATOR
REM --------------------------------------------
echo Starting Orchestrator...
start "Orchestrator" cmd /k "cd /d %ROOT% && py orchestrator_bot.py"
timeout /t 2 >nul

REM --------------------------------------------
REM 3. HUD BACKEND (FLASK)
REM --------------------------------------------
echo Starting HUD Backend...
start "HUD Backend" cmd /k "cd /d %ROOT%\dashboard && py server.py"
timeout /t 2 >nul

REM --------------------------------------------
REM 4. OPEN HUD UI
REM --------------------------------------------
echo Launching HUD UI...
start http://localhost:5000
timeout /t 2 >nul

REM --------------------------------------------
REM 5. COMMANDER
REM --------------------------------------------
if exist "%ROOT%\commander_ws.py" (
    echo Starting Commander...
    start "Commander" cmd /k "cd /d %ROOT% && py commander_ws.py"
)

REM --------------------------------------------
REM 6. BROWSER AGENT
REM --------------------------------------------
if exist "%ROOT%\browser_agent.py" (
    echo Starting Browser Agent...
    start "Browser Agent" cmd /k "cd /d %ROOT% && py browser_agent.py"
)

REM --------------------------------------------
REM 7. ALL BOTS IN /bots FOLDER
REM --------------------------------------------
echo Starting Bots...
for %%f in ("%ROOT%\bots\*.py") do (
    echo Launching %%~nxf...
    start "Bot - %%~nxf" cmd /k "cd /d %ROOT%\bots && py %%~nxf"
)

REM --------------------------------------------
REM 8. ANY OTHER TOP-LEVEL BOT FILES
REM --------------------------------------------
for %%f in (
    autonomy.py
    bot_runner.py
    bot_sandbox.py
    engineer_sandbox_adapter.py
    health_monitor.py
    predictive_core.py
) do (
    if exist "%ROOT%\%%f" (
        echo Launching %%f...
        start "Bot - %%f" cmd /k "cd /d %ROOT% && py %%f"
    )
)

echo.
echo ============================================
echo      HOMIEVERSE OS — FULL SWARM ONLINE
echo ============================================
echo.
pause
