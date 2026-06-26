# NOTE: This is a legacy/minimal API entry point. Use backend/main.py for full functionality.
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import os

app = FastAPI(
    title="Invoice Approval and Payment Workflow",
    description="Invoice Approval & Payment Workflow API",
    version="1.0.0"
)

# TODO: Add TrustedHostMiddleware and HTTPSRedirectMiddleware for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Invoice Approval and Payment Workflow API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)