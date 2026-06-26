@echo off
cd /d C:\InvoiceFlow
set PYTHONPATH=C:\InvoiceFlow
set BACKEND_BASE_URL=http://localhost:8000
C:\InvoiceFlow\venv\Scripts\python.exe -m streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0
