# InvoiceFlow Auto-Restart Server
# Restarts backend and frontend automatically if they crash

$WorkDir = "C:\InvoiceFlow"
$VenvPython = "$WorkDir\venv\Scripts\python.exe"
$LogDir = "$WorkDir\logs"

if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$timestamp - $Message" | Out-File -FilePath "$LogDir\auto_start.log" -Append
}

function Wait-ForNetwork {
    while ($true) {
        try {
            $result = Test-Connection -ComputerName "8.8.8.8" -Count 1 -Quiet -TimeoutSeconds 3
            if ($result) { return }
        } catch {}
        Write-Log "Network not available, retrying in 10 seconds..."
        Start-Sleep -Seconds 10
    }
}

function Start-Backend {
    while ($true) {
        Wait-ForNetwork
        Write-Log "Starting Backend..."
        try {
            $env:PYTHONPATH = $WorkDir
            $process = Start-Process -FilePath $VenvPython -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000" -WorkingDirectory $WorkDir -NoNewWindow -PassThru -RedirectStandardOutput "$LogDir\backend.log" -RedirectStandardError "$LogDir\backend_error.log"
            $process.WaitForExit()
            Write-Log "Backend crashed with exit code $($process.ExitCode). Restarting in 5 seconds..."
        } catch {
            Write-Log "Backend error: $_. Restarting in 5 seconds..."
        }
        Start-Sleep -Seconds 5
    }
}

function Start-Frontend {
    while ($true) {
        Wait-ForNetwork
        Write-Log "Starting Frontend..."
        try {
            $env:BACKEND_BASE_URL = "http://localhost:8000"
            $process = Start-Process -FilePath $VenvPython -ArgumentList "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501", "--server.address", "0.0.0.0" -WorkingDirectory $WorkDir -NoNewWindow -PassThru -RedirectStandardOutput "$LogDir\frontend.log" -RedirectStandardError "$LogDir\frontend_error.log"
            $process.WaitForExit()
            Write-Log "Frontend crashed with exit code $($process.ExitCode). Restarting in 5 seconds..."
        } catch {
            Write-Log "Frontend error: $_. Restarting in 5 seconds..."
        }
        Start-Sleep -Seconds 5
    }
}

Write-Log "=== InvoiceFlow Auto-Start Server Initialized ==="

$backendJob = Start-Job -ScriptBlock { & "C:\InvoiceFlow\auto_start_backend.ps1" }
$frontendJob = Start-Job -ScriptBlock { & "C:\InvoiceFlow\auto_start_frontend.ps1" }

Write-Log "Backend Job ID: $($backendJob.Id), Frontend Job ID: $($frontendJob.Id)"

while ($true) {
    if ($backendJob.State -ne "Running") {
        Write-Log "Backend job stopped. Restarting..."
        $backendJob = Start-Job -ScriptBlock { & "C:\InvoiceFlow\auto_start_backend.ps1" }
    }
    if ($frontendJob.State -ne "Running") {
        Write-Log "Frontend job stopped. Restarting..."
        $frontendJob = Start-Job -ScriptBlock { & "C:\InvoiceFlow\auto_start_frontend.ps1" }
    }
    Start-Sleep -Seconds 10
}
