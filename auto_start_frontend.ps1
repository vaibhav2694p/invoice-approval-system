# Auto-restart Frontend
$WorkDir = "C:\InvoiceFlow"
$VenvPython = "$WorkDir\venv\Scripts\python.exe"
$LogDir = "$WorkDir\logs"

while ($true) {
    try {
        $result = Test-Connection -ComputerName "8.8.8.8" -Count 1 -Quiet -TimeoutSeconds 3
        if (-not $result) {
            "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Network unavailable. Waiting..." | Out-File "$LogDir\auto_start.log" -Append
            Start-Sleep -Seconds 10
            continue
        }
    } catch {
        Start-Sleep -Seconds 10
        continue
    }

    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Starting Frontend..." | Out-File "$LogDir\auto_start.log" -Append
    $env:BACKEND_BASE_URL = "http://localhost:8000"
    $proc = Start-Process -FilePath $VenvPython -ArgumentList "-m","streamlit","run","frontend/app.py","--server.port","8501","--server.address","0.0.0.0" -WorkingDirectory $WorkDir -NoNewWindow -PassThru -RedirectStandardOutput "$LogDir\frontend.log" -RedirectStandardError "$LogDir\frontend_error.log"
    $proc.WaitForExit()
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Frontend crashed (exit $($proc.ExitCode)). Restarting in 5s..." | Out-File "$LogDir\auto_start.log" -Append
    Start-Sleep -Seconds 5
}
