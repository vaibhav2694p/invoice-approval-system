@echo off
:: InvoiceFlow — Quick Start Launcher (Manual)
:: One-click to start both Backend and Frontend

cd /d C:\InvoiceFlow

:: ── Check if already running ───────────────────
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo Backend already running on port 8000
    set BACKEND_RUNNING=1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" ^| findstr "LISTENING"') do (
    echo Frontend already running on port 8501
    set FRONTEND_RUNNING=1
)

if defined BACKEND_RUNNING if defined FRONTEND_RUNNING (
    echo.
    echo ======================================
    echo InvoiceFlow is already running!
    echo Backend:  http://localhost:8000
    echo Frontend: http://localhost:8501
    echo ======================================
    echo.
    pause
    exit /b 0
)

:: ── Kill stale processes ─────────────────────
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
timeout /t 2 /nobreak >nul

:: Ensure logs directory exists
if not exist "C:\InvoiceFlow\logs" mkdir "C:\InvoiceFlow\logs"

echo.
echo  ╔═══════════════════════════════════════════════════════╗
echo  ║                                                       ║
echo  ║     InvoiceFlow — Invoice Approval System        ║
echo  ║                                                       ║
echo  ║  Starting Backend  (http://localhost:8000)          ║
echo  ║  Starting Frontend (http://localhost:8501)          ║
echo  ║                                                       ║
echo  ╚═══════════════════════════════════════════════════════╝
echo.

:: Start backend
start "InvoiceFlow Backend" /min cmd /c "cd /d C:\InvoiceFlow && set PYTHONPATH=C:\InvoiceFlow && venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"

:: Wait for backend to initialize
timeout /t 5 /nobreak >nul

:: Start frontend
start "InvoiceFlow Frontend" /min cmd /c "cd /d C:\InvoiceFlow && set BACKEND_BASE_URL=http://localhost:8000 && venv\Scripts\python.exe -m streamlit run frontend\app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false"

timeout /t 3 /nobreak >nul

echo.
echo  ✅ Backend started:  http://localhost:8000
echo  ✅ Frontend started: http://localhost:8501
echo.
echo  Close this window when done. The servers will keep running in the background.
echo.

:: Open browser automatically
start "" "http://localhost:8501"

pause
