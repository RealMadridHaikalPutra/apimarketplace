#!/bin/bash

# TikTok Shop MVP Startup Script

echo "🚀 Starting TikTok Shop API Integration MVP..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your TikTok Shop credentials before running the app!"
    echo "   Required: TIKTOK_SHOP_APP_KEY, TIKTOK_SHOP_APP_SECRET, WEBHOOK_SECRET"
    exit 1
fi

# Start the application
echo "🎯 Starting FastAPI application..."
echo "📖 API Documentation will be available at: http://localhost:8000/docs"
echo "🔍 Alternative docs at: http://localhost:8000/redoc"
echo "💬 Chatbot endpoint: http://localhost:8000/chatbot/query"
echo ""

uvicorn main:app --reload --host 0.0.0.0 --port 8000