@echo off
:: InvoiceFlow — Quick One-Click Start
cd /d C:\InvoiceFlow

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
timeout /t 2 /nobreak >nul

if not exist "C:\InvoiceFlow\logs" mkdir "C:\InvoiceFlow\logs"

echo  [InvoiceFlow] Starting Backend  on port 8000...
start "InvoiceFlow Backend" /min cmd /c "cd /d C:\InvoiceFlow && set PYTHONPATH=C:\InvoiceFlow && venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"
timeout /t 5 /nobreak >nul

echo  [InvoiceFlow] Starting Frontend on port 8501...
start "InvoiceFlow Frontend" /min cmd /c "cd /d C:\InvoiceFlow && set BACKEND_BASE_URL=http://localhost:8000 && venv\Scripts\python.exe -m streamlit run frontend\app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false"
timeout /t 3 /nobreak >nul

echo.
echo  [InvoiceFlow] Backend:  http://localhost:8000
echo  [InvoiceFlow] Frontend: http://localhost:8501
echo  [InvoiceFlow] Ready! Close this window when done.
echo.
start "" "http://localhost:8501"
