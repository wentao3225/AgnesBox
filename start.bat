@echo off
rem Resolve the repo from this script's own location so the launcher keeps
rem working after the folder is moved, renamed or cloned onto another machine.
cd /d "%~dp0backend"
if not exist "main.py" (
    echo   ERROR: backend\main.py not found next to start.bat
    pause
    exit /b 1
)

echo ========================================
echo   AgnesBox Backend
echo ========================================
echo.

echo [Step 1] Preparing venv...
if exist "venv\Scripts\python.exe" (
    echo   venv already exists
    goto :install
)
rem Prefer the py launcher, then fall back to python on PATH.
py -3 -m venv venv 2>nul
if exist "venv\Scripts\python.exe" goto :created
python -m venv venv 2>nul
if not exist "venv\Scripts\python.exe" (
    echo   ERROR: Python not found. Install Python 3.8+ from https://www.python.org/downloads/
    pause
    exit /b 1
)
:created
echo   venv created

:install
echo.
echo [Step 2] Installing deps...
venv\Scripts\python.exe -m pip install -r requirements.txt

echo.
echo [Step 3] Starting backend...
echo   Backend:  http://localhost:9000
echo   API Docs: http://localhost:9000/docs
echo.
venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 9000
