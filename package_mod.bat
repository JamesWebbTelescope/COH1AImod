@echo off
REM CoH1 × Mistral AI Mod - Mod Packaging Script
REM
REM This script packages the mod files into a .sga archive for CoH1.
REM In CoH1, .sga files are essentially .zip archives loaded as AI mods.
REM
REM Key features:
REM   - Copies all SCAR modules + mod.ini to temp directory
REM   - Packages into .sga using 7-Zip (preferred) or PowerShell/tar (fallback)
REM   - Verifies mod.ini presence (required for CoH1 AI mod loading)
REM   - Shows archive contents for verification
REM   - Prints installation instructions
REM
REM Usage:
REM   package_mod.bat             - Creates coh1_mistral_ai.sga (uses mod.ini name)
REM   package_mod.bat MyModName   - Creates MyModName.sga (overrides mod name)
REM
REM Prerequisites:
REM   - 7-Zip installed at "C:\Program Files\7-Zip\7z.exe" (recommended)
REM   - Or PowerShell 5.1+ with Compress-Archive module
REM   - Or GNU tar available in PATH

setlocal

set MOD_NAME=coh1_mistral_ai
set MOD_VERSION=0.2.0

if not "%~1"=="" (
    set MOD_NAME=%~1
)

REM Attempt to read mod name from mod.ini if available
if exist scar\mod.ini (
    for /f "useback tokens=*" %%N in (scar\mod.ini) do (
        if /i "%%N"==[General] set MOD_NAME=""
    )
    if "%MOD_NAME%"=="" (
        REM mod.ini exists and appeared to have [General] section; keep default
        echo Using mod name from argument or default: %MOD_NAME%
    )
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

REM Copy mod.ini file (CRITICAL - must be included for CoH1 AI mod loading)
copy scar\mod.ini "%TEMP_DIR%\mod.ini" >nul

REM Verify all files were copied
if not exist "%TEMP_DIR%\mod.ini" (
    echo ERROR: mod.ini not found in scar directory
    echo Please ensure scar\mod.ini exists with [General] section
    rmdir /s /q "%TEMP_DIR%" >nul 2>&1
    exit /b 1
)

echo Checking files in temp directory...
dir "%TEMP_DIR%\*.scar" /b
echo MOD.ini: present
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
    REM Use PowerShell (Windows 10/11)
    powershell -command "& {Set-Location '%TEMP_DIR%'; Compress-Archive -Path * -DestinationPath '..\%SGA_FILE%' -CompressionLevel Optimal}" >nul 2>&1
    
    if not exist "%SGA_FILE%" (
        REM Fallback: Use tar from parent directory (Git Bash, WSL, etc.)
        cd ..
        pushd "%TEMP_DIR%"
        tar -czf "..\%SGA_FILE%" . >nul 2>&1
        popd
    )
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
    echo.
    echo Packaging options:
    echo   1. Install 7-Zip at "C:\Program Files\7-Zip\7z.exe" (recommended)
    echo   2. Ensure PowerShell 5.1+ is available (Windows 10/11)
    echo   3. Install GNU tar (Git Bash, WSL, Cygwin)
    echo.
    echo Default: uses 7-Zip if available, otherwise PowerShell, then tar
)

endlocal
