#!/bin/bash
# Startup script for AI Language Teacher

set -e

echo "🌍 AI Language Teacher - Startup"
echo "================================="

# Check for .env file
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Copying from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env and add your ANTHROPIC_API_KEY"
    echo "   Then run this script again."
    exit 1
fi

# Check for API key (supports both Anthropic and Groq)
if grep -q "LLM_PROVIDER=groq" .env; then
    if grep -q "your-groq-api-key-here" .env; then
        echo "⚠️  GROQ_API_KEY not set in .env"
        echo "   Please edit .env and add your Groq API key (get free at https://console.groq.com)"
        exit 1
    fi
else
    if grep -q "your-anthropic-api-key-here" .env; then
        echo "⚠️  ANTHROPIC_API_KEY not set in .env"
        echo "   Please edit .env and add your Anthropic API key"
        exit 1
    fi
fi

echo "✅ Environment configured"

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate and install dependencies
echo "📥 Installing dependencies..."
source venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Initialize database
echo "🗄️  Initializing database..."
python -c "
import asyncio
from src.database import init_db
asyncio.run(init_db())
print('Database initialized')
"

echo ""
echo "🚀 Starting services..."
echo "   API: http://localhost:8000"
echo "   Frontend: http://localhost:8501"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Start API in background
source venv/bin/activate
python -m src.main &
API_PID=$!

# Give API time to start
sleep 3

# Start frontend
streamlit run frontend/app.py --server.port=8501 --server.address=0.0.0.0

# Cleanup on exit
kill $API_PID 2>/dev/null || true