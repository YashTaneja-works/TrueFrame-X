@echo off
setlocal
title TrueFrame-X public server
cd /d "%~dp0backend"

rem --- 1. Backend (skipped if something already answers on port 8000) ---
powershell -NoProfile -Command "try { Invoke-RestMethod http://localhost:8000/health -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if %errorlevel% neq 0 (
    echo Starting backend...
    start "TrueFrame-X backend" /min "%~dp0backend\venv\Scripts\python.exe" main.py
    powershell -NoProfile -Command "for ($i=0; $i -lt 60; $i++) { try { Invoke-RestMethod http://localhost:8000/health -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep 2 } }; exit 1"
    if errorlevel 1 ( echo Backend did not start. Check backend\logs. & pause & exit /b 1 )
)
echo Backend is up.

rem --- 2. Public address (fixed ngrok domain) ---
echo.
echo   App / API:  https://customer-niece-catty.ngrok-free.dev
echo   Dashboard:  https://customer-niece-catty.ngrok-free.dev/dashboard/
echo.
"D:\Tools\ngrok\ngrok.exe" http 8000 --url=customer-niece-catty.ngrok-free.dev --config "D:\Tools\ngrok\ngrok.yml"
pause
