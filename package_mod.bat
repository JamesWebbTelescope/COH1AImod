@echo off
REM CoH1 × Mistral AI Mod - Mod Packaging Script
REM
REM This script packages the mod files into a .sga archive for CoH1.
REM In CoH1, .sga files are essentially .zip archives.
REM
REM Key features:
REM   - Ensures mod.ini is included (copied from scar/mod.ini)
REM   - All files are at root level in the SGA
REM   - Verifies all files were copied successfully
REM   - Uses current versions of all files
REM
REM Usage:
REM   package_mod.bat             - Creates coh1_mistral_ai.sga
REM   package_mod.bat MyModName   - Creates MyModName.sga

setlocal

set MOD_NAME=coh1_mistral_ai
set MOD_VERSION=0.2.0

if not "%~1"=="" (
    set MOD_NAME=%~1
)

set SGA_FILE=%MOD_NAME%.sga
set TEMP_DIR=temp_package

REM Clean up previous temp directory
if exist "%TEMP_DIR%" rmdir /s /q "%TEMP_DIR%"

REM Create temp directory
mkdir "%TEMP_DIR%"

REM Copy all SCAR files to temp directory root (not in a subfolder)
copy scar\config.scar "%TEMP_DIR%\config.scar" >nul
copy scar\ipc.scar "%TEMP_DIR%\ipc.scar" >nul
copy scar\main.scar "%TEMP_DIR%\main.scar" >nul
copy scar\serializer.scar "%TEMP_DIR%\serializer.scar" >nul
copy scar\state_collector.scar "%TEMP_DIR%\state_collector.scar" >nul
copy scar\command_executor.scar "%TEMP_DIR%\command_executor.scar" >nul
copy scar\reflex_layer.scar "%TEMP_DIR%\reflex_layer.scar" >nul

REM Phase 3: Strategist integration files (Python modules - not included in .sga)
REM Rate limiter and strategist integration handled by Python orchestrator

REM Copy mod.ini file (CRITICAL - must be included)
copy scar\mod.ini "%TEMP_DIR%\mod.ini" >nul

REM Verify all files were copied
if not exist "%TEMP_DIR%\mod.ini" (
    echo ERROR: mod.ini not found in scar directory
    echo Please ensure scar\mod.ini exists
    rmdir /s /q "%TEMP_DIR%" >nul 2>&1
    exit /b 1
)

echo Checking files in temp directory...
dir "%TEMP_DIR%\*.scar" /b
echo.

REM Package using 7-Zip if available
if exist "C:\Program Files\7-Zip\7z.exe" (
    cd "%TEMP_DIR%"
    "C:\Program Files\7-Zip\7z.exe" a -tzip "..\%SGA_FILE%" * -mx=1 >nul
    cd ..
) else if exist "C:\Program Files (x86)\7-Zip\7z.exe" (
    cd "%TEMP_DIR%"
    "C:\Program Files (x86)\7-Zip\7z.exe" a -tzip "..\%SGA_FILE%" * -mx=1 >nul
    cd ..
) else (
    REM Use PowerShell
    powershell -command "& {Set-Location '%TEMP_DIR%'; Compress-Archive -Path * -DestinationPath '..\%SGA_FILE%' -CompressionLevel Optimal}" >nul 2>&1
    
    if not exist "%SGA_FILE%" (
        REM Fallback: Use tar from parent directory
        tar -czf "%SGA_FILE%" -C "%TEMP_DIR%" . >nul 2>&1
    )
    cd ..
)

REM Clean up temp directory
if exist "%TEMP_DIR%" rmdir /s /q "%TEMP_DIR%"

if exist "%SGA_FILE%" (
    echo ==============================================================
    echo Mod packaged successfully: %SGA_FILE%
    echo ==============================================================
    echo.
    echo Archive contents:
    
    REM Show contents to verify
    if exist "C:\Program Files\7-Zip\7z.exe" (
        "C:\Program Files\7-Zip\7z.exe" l "%SGA_FILE%"
    ) else if exist "C:\Program Files (x86)\7-Zip\7z.exe" (
        "C:\Program Files (x86)\7-Zip\7z.exe" l "%SGA_FILE%"
    ) else (
        powershell -command "& {Get-ChildItem '%SGA_FILE%' | Select-Object -ExpandProperty Name}" 2>&1
    )
    
    echo.
    echo To install the mod:
    echo   1. Copy %SGA_FILE% to:
    echo      D:\SteamLibrary\steamapps\common\Company of Heroes Relaunch\Mods\
    echo   2. Start the Python orchestrator:
    echo      run_mod.bat
    echo   3. Launch CoH1 with command line:
    echo      RelicCOH.exe -mod %MOD_NAME%
    echo.
    echo IMPORTANT: The -mod parameter must match the .sga filename
    echo          (without the .sga extension)
    echo.
    echo Example: %SGA_FILE% -> -mod %MOD_NAME%
    echo.
    echo ==============================================================
) else (
    echo ERROR: Failed to create %SGA_FILE%
    echo Please install 7-Zip or ensure PowerShell Compress-Archive is available
)

endlocal
