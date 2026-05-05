#!/bin/bash
# AutoStrike V1.0 - Startup Script

echo "==================================="
echo "    Starting AutoStrike V1.0..."
echo "==================================="

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "[1/2] Starting FastAPI Backend on port 8000..."
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

echo "[2/2] Starting React Frontend on port 5173..."
cd ../frontend
npm run dev -- --port 5173 &
FRONTEND_PID=$!

echo "==================================="
echo "      AutoStrike is running!       "
echo "      http://localhost:5173        "
echo "==================================="
echo "Opening browser in 3 seconds..."
sleep 3
open http://localhost:5173

echo "Press [ENTER] to stop servers and exit..."
read

echo "Stopping AutoStrike servers..."
kill $BACKEND_PID
kill $FRONTEND_PID
echo "Goodbye!"
