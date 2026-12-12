@echo off
REM CoH1 × Mistral AI Mod - Run Script
REM
REM This script runs the Python orchestrator service for the mod.
REM
REM Usage:
REM   run_mod.bat              - Run with default config (normal mode)
REM   run_mod.bat --test       - Run in test mode with mock data
REM   run_mod.bat --debug      - Run with debug logging (INFO level)
REM   run_mod.bat --test --debug - Run in test mode with debug logging
REM   run_mod.bat --config PATH - Use specific config file path
REM
REM What the orchestrator does:
REM   - Reads game state from SCAR mod via file polling IPC
REM   - Makes AI decisions using Mistral API (or mock in test mode)
REM   - Sends commands back to SCAR mod (BUILD, CAPTURE, ATTACK_MOVE, etc.)
REM   - Enforces safety checks (resources, population, pathfinding, legality)
REM   - Logs all game state for post-match analysis
REM   - Supports fallback to reflex-only mode if Mistral unavailable
REM
REM Phase 3 features active:
REM   - Rate limiter (Feature 4.4) limits Mistral API calls per match
REM   - Full strategic cycle: state → prompt → AI → intent → command → execution
REM   - Difficulty doctrines (Easy/Normal/Hard/Expert) via prompt engine
REM   - JSON mode for structured AI intents
REM   - Game history manager for context-aware decisions

setlocal

set PYTHON=python
set SCRIPT_DIR=%~dp0

REM Check if Python is in PATH
%PYTHON% --version >nul 2>&1
if errorlevel 1 (
    echo Checking for Python...
    where python >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python not found in PATH
        echo Please install Python 3.10+ and add it to your PATH
        goto :EOF
    )
)

REM Navigate to the mod directory
cd /d "%SCRIPT_DIR%"

echo ==============================================================
echo CoH1 × Mistral AI Mod Orchestrator
echo ==============================================================
echo.

REM Show config if specified
if "%~1"=="--config" (
    if "%~2"=="" (
        echo ERROR: --config requires a PATH argument
        echo Usage: run_mod.bat --config PATH
        goto :EOF
    )
    echo Using config: %~2
    set CONFIG_ARG=--config %~2
) else (
    echo Starting the orchestrator service...
    echo.
    echo The orchestrator will:
    echo   - Read game state from SCAR mod via file polling IPC
    echo   - Make AI decisions using Mistral API (or mock in test mode)
    echo   - Send commands back to SCAR mod (BUILD, CAPTURE, ATTACK_MOVE, etc.)
    echo   - Enforce safety checks (resources, population, pathfinding, legality)
    echo   - Log all game state for analysis
    echo   - Support fallback to reflex-only mode if Mistral unavailable
    echo.
)

echo Press Ctrl+C to stop the service
echo.

REM Run the orchestrator with all passed arguments
%PYTHON% python\main.py %*

REM Phase 3: Orchestrator-Mistral integration active
REM - Rate limiter (Feature 4.4) integrated into strategic tick
REM - Full strategic cycle: state → prompt → AI → intent → command → execution
REM - Difficulty doctrines (Easy/Normal/Hard/Expert) via prompt engine
REM - JSON mode for structured AI intents
REM - Game history manager for context-aware decisions

echo.
echo Orchestrator stopped
echo.

endlocal
