@echo off
REM Startup script for AI Language Teacher (Windows)

echo 🌍 AI Language Teacher - Startup
echo =================================

REM Check for .env file
if not exist .env (
    echo ⚠️  No .env file found. Copying from .env.example...
    copy .env.example .env
    echo 📝 Please edit .env and add your GROQ_API_KEY
    echo    Then run this script again.
    pause
    exit /b 1
)

REM Check for API key
findstr /C:"your-groq-api-key-here" .env >nul
if %errorlevel% equ 0 (
    echo ⚠️  GROQ_API_KEY not set in .env
    echo    Please edit .env and add your Groq API key (get free at https://console.groq.com)
    pause
    exit /b 1
)

echo ✅ Environment configured

REM Create virtual environment if not exists
if not exist venv (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate and install dependencies
echo 📥 Installing dependencies...
call venv\Scripts\activate
python -m pip install --upgrade pip -q
pip install -r requirements.txt -q

REM Initialize database
echo 🗄️  Initializing database...
python -c "
import asyncio
from src.database import init_db
asyncio.run(init_db())
print('Database initialized')
"

echo.
echo 🚀 Starting services...
echo    API: http://localhost:8000
echo    Frontend: http://localhost:8501
echo    API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop
echo.

REM Start API in background
start /B cmd /C "call venv\Scripts\activate && python -m src.main"

REM Give API time to start
timeout /t 3 /nobreak >nul

REM Start frontend
call venv\Scripts\activate
streamlit run frontend/app.py --server.port=8501 --server.address=0.0.0.0