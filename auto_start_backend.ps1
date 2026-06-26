# Auto-restart Backend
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

    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Starting Backend..." | Out-File "$LogDir\auto_start.log" -Append
    $env:PYTHONPATH = $WorkDir
    $proc = Start-Process -FilePath $VenvPython -ArgumentList "-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000" -WorkingDirectory $WorkDir -NoNewWindow -PassThru -RedirectStandardOutput "$LogDir\backend.log" -RedirectStandardError "$LogDir\backend_error.log"
    $proc.WaitForExit()
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - Backend crashed (exit $($proc.ExitCode)). Restarting in 5s..." | Out-File "$LogDir\auto_start.log" -Append
    Start-Sleep -Seconds 5
}
