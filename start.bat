@echo off
cd /d "D:\桌面\Files\improve\tool\AgnesBox"

set PY=C:\Users\25626\AppData\Local\Microsoft\WindowsApps\python.exe

echo ========================================
echo   AgnesBox Backend
echo ========================================
echo.

echo [Step 1] Creating venv...
cd backend
if exist "venv" (
    echo   venv already exists
) else (
    "%PY%" -m venv venv
    echo   venv created
)

echo.
echo [Step 2] Installing deps...
call venv\Scripts\activate.bat
pip install -r requirements.txt

echo.
echo [Step 3] Starting backend...
echo   Backend:  http://localhost:9000
echo   API Docs: http://localhost:9000/docs
echo.
uvicorn main:app --reload --host 127.0.0.1 --port 9000
