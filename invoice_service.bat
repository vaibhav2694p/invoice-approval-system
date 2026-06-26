@echo off
:: InvoiceFlow — Auto-Restart Service Wrapper
:: Runs Backend (port 8000) and Frontend (port 8501) with auto-restart on crash
:: This script is called by Windows Task Scheduler at system boot

setlocal EnableDelayedExpansion

set "WORKDIR=C:\InvoiceFlow"
set "VENV=%WORKDIR%\venv\Scripts\python.exe"
set "LOGDIR=%WORKDIR%\logs"
set "PIDDIR=%WORKDIR%\pids"

:: Ensure directories exist
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
if not exist "%PIDDIR%" mkdir "%PIDDIR%"

:: ── Helper Functions ─────────────────────────────────
goto :MAIN

:LOG
    echo [%date% %time%] %~1 >> "%LOGDIR%\service.log"
    goto :EOF

:KILL_ON_PORT
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%~1" ^| findstr "LISTENING"') do (
        taskkill /PID %%a /F >nul 2>&1
        call :LOG "Killed process on port %~1 (PID %%a)"
    )
    goto :EOF

:CHECK_BACKEND
    :: Check if backend responds
    powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://localhost:8000/' -TimeoutSec 3 -ErrorAction Stop; exit 0 } catch { exit 1 }" >nul 2>&1
    if %errorlevel% == 0 (
        exit /b 0
    ) else (
        exit /b 1
    )
    goto :EOF

:CHECK_FRONTEND
    :: Check if frontend responds
    powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://localhost:8501/_stcore/health' -TimeoutSec 3 -ErrorAction Stop; exit 0 } catch { exit 1 }" >nul 2>&1
    if %errorlevel% == 0 (
        exit /b 0
    ) else (
        exit /b 1
    )
    goto :EOF

:START_BACKEND
    call :KILL_ON_PORT 8000
    call :LOG "Starting Backend on port 8000..."
    cd /d "%WORKDIR%"
    set PYTHONPATH=%WORKDIR%
    start "InvoiceFlow Backend" /min cmd /c "cd /d %WORKDIR% && set PYTHONPATH=%WORKDIR% && :BLOOP && %VENV% -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --log-level info >> %LOGDIR%\backend.log 2>&1 && goto :EOF || (call :LOG ^"Backend crashed, restarting in 5s...^" && timeout /t 5 /nobreak >nul && goto BLOOP)"
    goto :EOF

:START_FRONTEND
    call :KILL_ON_PORT 8501
    call :LOG "Starting Frontend on port 8501..."
    cd /d "%WORKDIR%"
    set BACKEND_BASE_URL=http://localhost:8000
    start "InvoiceFlow Frontend" /min cmd /c "cd /d %WORKDIR% && set BACKEND_BASE_URL=http://localhost:8000 && :FLOOP && %VENV% -m streamlit run frontend\app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false >> %LOGDIR%\frontend.log 2>&1 && goto :EOF || (call :LOG ^"Frontend crashed, restarting in 5s...^" && timeout /t 5 /nobreak >nul && goto FLOOP)"
    goto :EOF

:MAIN
    call :LOG "=============================================="
    call :LOG "InvoiceFlow Service Started"
    call :LOG "=============================================="

    :: ── Kill any existing instances ──────────────────
    call :KILL_ON_PORT 8000
    call :KILL_ON_PORT 8501
    timeout /t 2 /nobreak >nul

    :: ── Start services ─────────────────────────────
    call :START_BACKEND
    timeout /t 5 /nobreak >nul
    call :START_FRONTEND

    call :LOG "Both services started. Entering health monitor loop..."

    :: ── Health Monitor Loop ─────────────────────────
    :MONITOR
        timeout /t 30 /nobreak >nul

        :: Check backend health
        call :CHECK_BACKEND
        if %errorlevel% neq 0 (
            call :LOG "ALERT: Backend is not responding. Restarting..."
            call :START_BACKEND
            timeout /t 5 /nobreak >nul
        )

        :: Check frontend health
        call :CHECK_FRONTEND
        if %errorlevel% neq 0 (
            call :LOG "ALERT: Frontend is not responding. Restarting..."
            call :START_FRONTEND
            timeout /t 5 /nobreak >nul
        )

    goto MONITOR

    endlocal
