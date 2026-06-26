@echo off
cd /d C:\InvoiceFlow
set PYTHONPATH=C:\InvoiceFlow
echo Starting InvoiceFlow Backend...
C:\InvoiceFlow\venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
pause
