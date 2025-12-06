@echo off
REM TikTok Shop MVP Startup Script for Windows

echo 🚀 Starting TikTok Shop API Integration MVP...

REM Check if virtual environment exists
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔌 Activating virtual environment...
call venv\Scripts\activate

REM Install/update dependencies
echo 📚 Installing dependencies...
pip install -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo ⚙️  Creating .env file from template...
    copy .env.example .env
    echo ⚠️  Please edit .env file with your TikTok Shop credentials before running the app!
    echo    Required: TIKTOK_SHOP_APP_KEY, TIKTOK_SHOP_APP_SECRET, WEBHOOK_SECRET
    pause
    exit /b 1
)

REM Start the application
echo 🎯 Starting FastAPI application...
echo 📖 API Documentation will be available at: http://localhost:8000/docs
echo 🔍 Alternative docs at: http://localhost:8000/redoc  
echo 💬 Chatbot endpoint: http://localhost:8000/chatbot/query
echo.

uvicorn main:app --reload --host 0.0.0.0 --port 8000