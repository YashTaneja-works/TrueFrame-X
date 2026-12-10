@echo off
echo ============================================================
echo   DeepGuard — Project Setup Script
echo   Real-Time AI-Generated Media Detection System
echo ============================================================
echo.

:: Check Python
echo [1/6] Checking Python...
python --version 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Python not found. Install Python 3.11+ from python.org
    pause & exit /b 1
)

:: Create virtual environment
echo.
echo [2/6] Creating Python virtual environment...
cd backend
if not exist venv (
    python -m venv venv
    echo Virtual environment created.
) else (
    echo Virtual environment already exists.
)

:: Activate and install dependencies
echo.
echo [3/6] Installing Python dependencies...
call venv\Scripts\activate.bat

echo Installing PyTorch with CUDA 12.6 support...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126 -q

echo Installing remaining dependencies...
pip install -r requirements.txt -q

echo.
echo [4/6] Creating necessary directories...
mkdir data 2>nul
mkdir logs 2>nul
mkdir models 2>nul

echo.
echo [5/6] Verifying dataset location...
if exist "..\datasets\Celeb-DF-v2" (
    echo Dataset found at datasets\Celeb-DF-v2
    python training\download_dataset.py --validate
) else (
    echo WARNING: Celeb-DF-v2 dataset not found.
    echo Run: python training\download_dataset.py for instructions.
)

cd ..

:: Dashboard setup
echo.
echo [6/6] Installing dashboard dependencies...
cd dashboard
if exist node_modules (
    echo node_modules already exists, skipping npm install.
) else (
    npm install --silent
)
cd ..

echo.
echo ============================================================
echo   Setup Complete!
echo ============================================================
echo.
echo NEXT STEPS:
echo.
echo 1. Download Celeb-DF v2 dataset:
echo    cd backend
echo    python training\download_dataset.py
echo.
echo 2. Fine-tune the model (requires dataset):
echo    cd backend
echo    venv\Scripts\activate
echo    python training\train.py
echo.
echo 3. Start the backend API:
echo    cd backend
echo    venv\Scripts\activate
echo    python main.py
echo.
echo 4. Start the research dashboard:
echo    cd dashboard
echo    npm run dev
echo    Open: http://localhost:3000
echo.
echo 5. Build the Flutter Android app:
echo    cd android_app
echo    flutter pub get
echo    flutter run
echo.
echo 6. (Optional) Run Docker:
echo    docker-compose up --build
echo.
echo ============================================================
pause
