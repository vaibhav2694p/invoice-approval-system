# InvoiceFlow — System Diagnostic & Health Check
# Run this to verify everything is installed and running correctly

$WorkDir = "C:\InvoiceFlow"
$LogDir = "$WorkDir\logs"
$VenvPython = "$WorkDir\venv\Scripts\python.exe"

Write-Host ""
Write-Host "╔═══════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║                                                           ║" -ForegroundColor Cyan
Write-Host "║     InvoiceFlow — System Diagnostic Check            ║" -ForegroundColor Cyan
Write-Host "║                                                           ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ── 1. Check Directories ───────────────────────────────────
$checks = @(
    @{ Path = $WorkDir; Label = "Work Directory" },
    @{ Path = "$WorkDir\venv"; Label = "Virtual Environment" },
    @{ Path = $VenvPython; Label = "Python Executable" },
    @{ Path = "$WorkDir\backend\main.py"; Label = "Backend Entry" },
    @{ Path = "$WorkDir\frontend\app.py"; Label = "Frontend Entry" },
    @{ Path = "$WorkDir\invoiceflow_service.bat"; Label = "Service Script" },
    @{ Path = "$WorkDir\install_service.ps1"; Label = "Installer Script" }
)

$allOk = $true
foreach ($c in $checks) {
    $exists = Test-Path $c.Path
    $color = if ($exists) { "Green" } else { "Red" }
    $symbol = if ($exists) { "✓" } else { "✗" }
    Write-Host "  $symbol $($c.Label)".PadRight(40) -ForegroundColor $color -NoNewline
    Write-Host $c.Path -ForegroundColor DarkGray
    if (-not $exists) { $allOk = $false }
}

Write-Host ""

# ── 2. Check Python Dependencies ───────────────────────────
if (Test-Path $VenvPython) {
    Write-Host "  Python Dependencies:" -ForegroundColor Cyan
    $deps = @("fastapi", "uvicorn", "sqlalchemy", "pydantic", "streamlit", "fpdf", "httpx")
    foreach ($d in $deps) {
        $result = & $VenvPython -c "import $d; print('OK')" 2>$null
        $color = if ($result -eq "OK") { "Green" } else { "Red" }
        $symbol = if ($result -eq "OK") { "✓" } else { "✗" }
        Write-Host "    $symbol $d" -ForegroundColor $color
        if ($result -ne "OK") { $allOk = $false }
    }
}

Write-Host ""

# ── 3. Check Running Services ──────────────────────────────
Write-Host "  Service Status:" -ForegroundColor Cyan
$backendRunning = (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue).Count -gt 0
$frontendRunning = (Get-NetTCPConnection -LocalPort 8501 -ErrorAction SilentlyContinue).Count -gt 0

$color = if ($backendRunning) { "Green" } else { "Red" }
$symbol = if ($backendRunning) { "✓" } else { "✗" }
Write-Host "    $symbol Backend (port 8000): $(if ($backendRunning) {'RUNNING'} else {'STOPPED'})" -ForegroundColor $color

$color = if ($frontendRunning) { "Green" } else { "Red" }
$symbol = if ($frontendRunning) { "Green" } else { "Red" }
Write-Host "    $symbol Frontend (port 8501): $(if ($frontendRunning) {'RUNNING'} else {'STOPPED'})" -ForegroundColor $color

Write-Host ""

# ── 4. Check Auto-Start Task ─────────────────────────────
Write-Host "  Auto-Start Task:" -ForegroundColor Cyan
$task = Get-ScheduledTask -TaskName "InvoiceFlow Global Auto-Start" -ErrorAction SilentlyContinue
if ($task) {
    $taskState = $task.State
    $taskColor = if ($taskState -eq "Ready" -or $taskState -eq "Running") { "Green" } else { "Yellow" }
    Write-Host "    ✓ Task installed: State = $taskState" -ForegroundColor $taskColor
    Write-Host "    → Next run: $($task.NextRunTime)" -ForegroundColor DarkGray
} else {
    Write-Host "    ✗ Auto-start task NOT installed" -ForegroundColor Red
    Write-Host "    → Run: C:\InvoiceFlow\install_service.ps1 (as Administrator)" -ForegroundColor Yellow
    $allOk = $false
}

Write-Host ""

# ── 5. Check Logs ────────────────────────────────────────
Write-Host "  Recent Logs:" -ForegroundColor Cyan
$logFiles = @("$LogDir\service.log", "$LogDir\backend.log", "$LogDir\frontend.log")
foreach ($lf in $logFiles) {
    if (Test-Path $lf) {
        $size = (Get-Item $lf).Length
        $sizeStr = if ($size -gt 1024*1024) { "{0:N1} MB" -f ($size/1024/1024) } else { "{0:N0} KB" -f ($size/1024) }
        Write-Host "    ✓ $(Split-Path $lf -Leaf) ($sizeStr)" -ForegroundColor Green
    } else {
        Write-Host "    ✗ $(Split-Path $lf -Leaf) (not found)" -ForegroundColor Red
    }
}

Write-Host ""

# ── Summary ───────────────────────────────────────────────
if ($allOk) {
    Write-Host "  ════════════════════════════════════════" -ForegroundColor Green
    Write-Host "  ✓ All checks passed! System is healthy." -ForegroundColor Green
    Write-Host "  ════════════════════════════════════════" -ForegroundColor Green
} else {
    Write-Host "  ════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  ⚠ Some checks failed. See details above." -ForegroundColor Yellow
    Write-Host "  ════════════════════════════════════════" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "  Quick Commands:" -ForegroundColor Cyan
Write-Host "    Start:  C:\InvoiceFlow\START_InvoiceFlow_Invoice_System.bat" -ForegroundColor White
Write-Host "    Stop:   .\install_service.ps1 -StopNow" -ForegroundColor White
Write-Host "    Status: .\install_service.ps1 -Status" -ForegroundColor White
Write-Host ""

Read-Host "Press Enter to exit"
