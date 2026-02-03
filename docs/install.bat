@echo off
title HomieverseOS — Initiation Ritual

echo.
echo ╔══════════════════════════════════════════════╗
echo ║        HOMIEVERSE OS — INITIATION RITUAL     ║
echo ╚══════════════════════════════════════════════╝
echo.
echo The system stirs...
echo A low hum rolls through the digital void...
echo.
echo Preparing to awaken your shard of the Homieverse...
echo.

REM ------------------------------------------------
REM Check for Python
REM ------------------------------------------------
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo ⚠ Python is not installed or not added to PATH.
    echo Please install Python 3.10+ and try again.
    pause
    exit /b
)

echo Python detected. Channeling its energy...
echo.


REM ------------------------------------------------
REM Check for Ollama
REM ------------------------------------------------
echo Checking for Ollama...

curl http://127.0.0.1:11434/api/tags >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo ⚠ Ollama is not installed or not running.
    echo.
    echo HomieverseOS requires Ollama for AI conversation and voice mode.
    echo.
    echo 1. Download Ollama:
    echo    https://ollama.com/download
    echo.
    echo 2. Install it (takes about 30 seconds)
    echo.
    echo 3. Then open a terminal and run:
    echo    ollama run llama3.1
    echo.
    echo After completing these steps, return here and press ENTER to continue.
    pause >nul
)

echo Ollama detected. The AI core hums awake...
echo.


REM ------------------------------------------------
REM Run the mythic installer
REM ------------------------------------------------
python install_homieverse.py

echo.
echo ╔══════════════════════════════════════════════╗
echo ║      RITUAL COMPLETE — SHARD INITIALIZED     ║
echo ╚══════════════════════════════════════════════╝
echo.
echo You may now awaken the Homieverse shard at will.
echo.
echo Press any key to depart the ritual chamber...
pause >nul
