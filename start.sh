#!/bin/bash
# IT Support RAG Chatbot - Full Stack Startup Script

set -e

echo "=================================="
echo "IT Support RAG Chatbot - Full Stack"
echo "=================================="
echo ""
echo "Starting:"
echo "1. FastAPI REST Server (http://localhost:8000)"
echo "2. Streamlit Web App (http://localhost:8503)"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found"
    exit 1
fi

# Install dependencies
echo "📦 Checking dependencies..."
python3 -m pip install -q -r requirements.txt 2>/dev/null || true

echo ""
echo "🚀 Starting FastAPI Server (port 8000)..."
echo "   Docs: http://localhost:8000/docs"
echo ""

# Start FastAPI in background
python3 -m uvicorn mcp_server:app --host 0.0.0.0 --port 8000 --reload &
FASTAPI_PID=$!

# Wait for server to start
sleep 3

echo "✅ FastAPI started (PID: $FASTAPI_PID)"
echo ""
echo "🚀 Starting Streamlit Web App (port 8503)..."
echo "   Access: http://localhost:8503"
echo ""

# Start Streamlit
python3 -m streamlit run app.py --server.port 8503

# Cleanup
kill $FASTAPI_PID 2>/dev/null || true
