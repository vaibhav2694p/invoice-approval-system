@echo off
cd /d C:\InvoiceFlow
set PYTHONPATH=C:\InvoiceFlow
C:\InvoiceFlow\venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
