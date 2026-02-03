@echo off
title Jarvis Swarm Status

echo.
echo ==========================================
echo        JARVIS SWARM STATUS CHECK
echo ==========================================
echo.

call :check_bot "orchestrator"
call :check_bot "architect"
call :check_bot "engineer"
call :check_bot "api"
call :check_bot "ui"
call :check_bot "automation"
call :check_bot "security"
call :check_bot "debugger"
call :check_bot "memory"
call :check_bot "cleanup"
call :check_bot "deployment"
call :check_bot "autonomy"

echo.
echo ==========================================
echo        STATUS CHECK COMPLETE
echo ==========================================
echo.
pause
exit /b

:check_bot
tasklist /FI "WINDOWTITLE eq %~1" | find /I "cmd.exe" >nul
if errorlevel 1 (
    echo [STOPPED]  %~1
) else (
    echo [RUNNING]  %~1
)
exit /b
