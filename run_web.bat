@echo off
echo ========================================
echo   QuantAgent V2.0 - Web Launch
echo ========================================
echo.

echo Starting backend (FastAPI on :8000)...
start "QuantAgent-Backend" cmd /c ".venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 2 /nobreak >nul

echo Starting frontend (Next.js on :3000)...
cd frontend
start "QuantAgent-Frontend" cmd /c "npm run dev"

timeout /t 5 /nobreak >nul

echo.
echo ========================================
echo   QuantAgent V2.0 is running!
echo   Open: http://localhost:3000
echo ========================================
echo.
echo Press any key to stop both servers...
pause >nul

taskkill /f /fi "WINDOWTITLE eq QuantAgent-Backend*" 2>nul
taskkill /f /fi "WINDOWTITLE eq QuantAgent-Frontend*" 2>nul
echo Stopped.
