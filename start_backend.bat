@echo off
setlocal enabledelayedexpansion
title TrueFrame-X AI Detection Server
cd /d "%~dp0backend"

echo ============================================================
echo   TrueFrame-X: AI-Generated Media Detection API Server
echo   Model: EfficientNet-B4 + MTCNN Face Extraction (CUDA)
echo ============================================================
echo.

set "PY_CMD="

:: 1. Check local virtual environment python
if exist "%~dp0backend\venv\Scripts\python.exe" (
    set "PY_CMD=%~dp0backend\venv\Scripts\python.exe"
    set "VIRTUAL_ENV=%~dp0backend\venv"
    goto :START_SERVER
)

:: 2. Check system PATH python
where python >nul 2>nul
if %errorlevel% equ 0 (
    set "PY_CMD=python"
    goto :START_SERVER
)

:: 3. Check standard Python install locations
if exist "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314\python.exe" (
    set "PY_CMD=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314\python.exe"
    goto :START_SERVER
)
if exist "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe" (
    set "PY_CMD=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe"
    goto :START_SERVER
)

echo [ERROR] Python was not found! Please ensure Python 3.12+ is installed.
pause
exit /b 1

:START_SERVER
echo Using Python: !PY_CMD!
set "PYTHONPATH=%~dp0backend\venv\Lib\site-packages;%~dp0backend;!PYTHONPATH!"

"!PY_CMD!" main.py

if %errorlevel% neq 0 (
    echo.
    echo Backend stopped with error code %errorlevel%.
    pause
)
