@echo off
setlocal EnableDelayedExpansion

set "WORKDIR=C:\InvoiceFlow"
set "VENV=%WORKDIR%\venv\Scripts\python.exe"
set "LOGDIR=%WORKDIR%\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"

set "BACKEND_LOG=%LOGDIR%\backend.log"
set "FRONTEND_LOG=%LOGDIR%\frontend.log"

echo [%date% %time%] InvoiceFlow Auto-Start Server initialized >> "%LOGDIR%\auto_start.log"

:WAIT_FOR_NETWORK
ping -n 1 8.8.8.8 >nul 2>&1
if %errorlevel% neq 0 (
    echo [%date% %time%] Network not available, retrying in 10 seconds... >> "%LOGDIR%\auto_start.log"
    timeout /t 10 /nobreak >nul
    goto WAIT_FOR_NETWORK
)
echo [%date% %time%] Network is available. >> "%LOGDIR%\auto_start.log"

cd /d "%WORKDIR%"

:: Start backend in a separate auto-restart window
echo [%date% %time%] Starting Backend... >> "%LOGDIR%\auto_start.log"
start "InvoiceFlow Backend" /min cmd /c "cd /d %WORKDIR% && set PYTHONPATH=%WORKDIR% && :B && %VENV% -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 >> %BACKEND_LOG% 2>&1 && goto :EOF || timeout /t 5 /nobreak >nul && goto B"

:: Wait for backend to start
timeout /t 5 /nobreak >nul

:: Start frontend in a separate auto-restart window
echo [%date% %time%] Starting Frontend... >> "%LOGDIR%\auto_start.log"
start "InvoiceFlow Frontend" /min cmd /c "cd /d %WORKDIR% && set BACKEND_BASE_URL=http://localhost:8000 && :F && %VENV% -m streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0 >> %FRONTEND_LOG% 2>&1 && goto :EOF || timeout /t 5 /nobreak >nul && goto F"

echo [%date% %time%] Both servers started. Monitoring... >> "%LOGDIR%\auto_start.log"

:MONITOR
timeout /t 30 /nobreak >nul
goto MONITOR
