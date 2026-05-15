#!/bin/bash
echo "========================================"
echo "  QuantAgent V2.0 - Web Launch"
echo "========================================"
echo ""

# Start backend
echo "Starting backend (FastAPI on :8000)..."
source .venv/Scripts/activate 2>/dev/null || source .venv/bin/activate 2>/dev/null
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Start frontend
echo "Starting frontend (Next.js on :3000)..."
cd frontend && npm run dev &
FRONTEND_PID=$!

sleep 5
echo ""
echo "========================================"
echo "  QuantAgent V2.0 is running!"
echo "  Open: http://localhost:3000"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop both servers..."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM
wait
