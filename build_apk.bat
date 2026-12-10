@echo off
setlocal enabledelayedexpansion
title Build TrueFrame-X APK
cd /d "%~dp0android_app"

echo ============================================================
echo   TrueFrame-X: Android APK Builder
echo ============================================================
echo.

set "FLUTTER_CMD="

:: 1. Check if flutter is directly accessible
where flutter >nul 2>nul
if %errorlevel% equ 0 (
    set "FLUTTER_CMD=flutter"
    goto :FOUND
)

:: 2. Check common known locations
if exist "E:\Flutter\bin\flutter.bat" (
    set "PATH=E:\Flutter\bin;!PATH!"
    set "FLUTTER_CMD=E:\Flutter\bin\flutter.bat"
    goto :FOUND
)
if exist "C:\src\flutter\bin\flutter.bat" (
    set "PATH=C:\src\flutter\bin;!PATH!"
    set "FLUTTER_CMD=C:\src\flutter\bin\flutter.bat"
    goto :FOUND
)
if exist "C:\flutter\bin\flutter.bat" (
    set "PATH=C:\flutter\bin;!PATH!"
    set "FLUTTER_CMD=C:\flutter\bin\flutter.bat"
    goto :FOUND
)
if exist "D:\flutter\bin\flutter.bat" (
    set "PATH=D:\flutter\bin;!PATH!"
    set "FLUTTER_CMD=D:\flutter\bin\flutter.bat"
    goto :FOUND
)

:PROMPT_USER
echo [!] Flutter SDK was not automatically detected in standard locations.
echo     (System PATH has 'E:\Flutter\bin', but that directory was not found)
echo.
echo If you installed Flutter elsewhere or have it on an external drive,
set /p "USER_FLUTTER_PATH=please enter the path to your Flutter folder (or press Enter to skip): "

if "%USER_FLUTTER_PATH%"=="" (
    goto :NO_FLUTTER
)

:: Remove enclosing quotes if user pasted with quotes
set "USER_FLUTTER_PATH=%USER_FLUTTER_PATH:"=%"

if exist "%USER_FLUTTER_PATH%\bin\flutter.bat" (
    set "PATH=%USER_FLUTTER_PATH%\bin;!PATH!"
    set "FLUTTER_CMD=%USER_FLUTTER_PATH%\bin\flutter.bat"
    goto :FOUND
) else if exist "%USER_FLUTTER_PATH%\flutter.bat" (
    set "PATH=%USER_FLUTTER_PATH%;!PATH!"
    set "FLUTTER_CMD=%USER_FLUTTER_PATH%\flutter.bat"
    goto :FOUND
) else (
    echo.
    echo [ERROR] flutter.bat was not found in "%USER_FLUTTER_PATH%".
    echo Please verify the folder path.
    echo.
    goto :PROMPT_USER
)

:NO_FLUTTER
echo.
echo ============================================================
echo   EXISTING PRE-COMPILED APK
echo ============================================================
if exist "build\app\outputs\flutter-apk\app-debug.apk" (
    echo A previously compiled APK is already ready to share on your phone:
    echo.
    echo   FILE PATH:
    echo   %CD%\build\app\outputs\flutter-apk\app-debug.apk
    echo.
    echo You can transfer this file to your phone right now via USB or WhatsApp.
    echo Note: To compile the latest code updates (HCI status bar, high-fidelity capture),
    echo please install or point to the Flutter SDK.
) else (
    echo No pre-existing APK found. Flutter SDK is required to build.
)
echo ============================================================
echo.
pause
exit /b 1

:FOUND
echo [+] Flutter SDK located.
echo.

:: Automatically ensure android/local.properties points to valid SDK paths
set "SDK_DIR=C:\\Users\\ASUS\\AppData\\Local\\Android\\Sdk"
set "FLUTTER_ROOT=D:\\flutter"
if exist "android\local.properties" (
    echo Updating android/local.properties with current SDK configuration...
    findstr /v /c:"sdk.dir" "android\local.properties" | findstr /v /c:"flutter.sdk" > "android\local.properties.tmp"
    echo sdk.dir=%SDK_DIR%>> "android\local.properties.tmp"
    echo flutter.sdk=%FLUTTER_ROOT%>> "android\local.properties.tmp"
    move /y "android\local.properties.tmp" "android\local.properties" >nul
)

rem API key for the app comes from backend\.env (never stored in the app source)
set "TFX_API_KEY="
for /f "usebackq tokens=1,* delims==" %%a in ("%~dp0backend\.env") do if /i "%%a"=="API_KEY" set "TFX_API_KEY=%%b"
if "!TFX_API_KEY!"=="" (
    echo [ERROR] API_KEY not found in backend\.env - the app could not talk to the server.
    pause
    exit /b 1
)

echo Running: flutter pub get...
call flutter pub get

echo.
echo Building Release APK (optimized for mobile)...
call flutter build apk --release --dart-define=TFX_API_KEY=!TFX_API_KEY!

if %errorlevel% neq 0 (
    echo.
    echo Release build encountered an issue. Building Debug APK instead...
    call flutter build apk --debug --dart-define=TFX_API_KEY=!TFX_API_KEY!
)

echo.
echo ============================================================
echo   SUCCESS! The APK file to share to your phone is located at:
echo.
if exist "build\app\outputs\flutter-apk\app-release.apk" (
    echo   FILE: %CD%\build\app\outputs\flutter-apk\app-release.apk
) else if exist "build\app\outputs\flutter-apk\app-debug.apk" (
    echo   FILE: %CD%\build\app\outputs\flutter-apk\app-debug.apk
)
echo ============================================================
echo.
pause
