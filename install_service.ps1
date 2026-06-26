# InvoiceFlow — Windows Auto-Start Service Installer
# Run as Administrator (Right-click PowerShell > Run as Administrator)
# This creates a Windows Task Scheduler task that auto-starts InvoiceFlow on boot

param(
    [switch]$Uninstall,
    [switch]$Status,
    [switch]$StartNow,
    [switch]$StopNow
)

$TaskName = "InvoiceFlow Global Auto-Start"
$ScriptPath = "C:\InvoiceFlow\invoiceflow_service.bat"
$LogDir = "C:\InvoiceFlow\logs"
$WorkDir = "C:\InvoiceFlow"

# Ensure directories exist
if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }

function Write-Status {
    param([string]$Message, [string]$Color = "White")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] $Message" -ForegroundColor $Color
}

function Test-Admin {
    $currentUser = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    return $currentUser.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# ── Check admin ─────────────────────────────────────
if (-not (Test-Admin)) {
    Write-Status "ERROR: Please run this script as Administrator!" "Red"
    Write-Status "Right-click PowerShell > Run as Administrator" "Yellow"
    pause
    exit 1
}

# ── Check if service script exists ───────────────────
if (-not (Test-Path $ScriptPath)) {
    Write-Status "ERROR: Service script not found at $ScriptPath" "Red"
    Write-Status "Make sure InvoiceFlow is installed at C:\InvoiceFlow" "Yellow"
    pause
    exit 1
}

# ── Check if VENV exists ─────────────────────────────
$VenvPython = "$WorkDir\venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Status "ERROR: Python virtual environment not found at $VenvPython" "Red"
    Write-Status "Run the InvoiceFlow setup first to create the venv" "Yellow"
    pause
    exit 1
}

# ── STATUS ────────────────────────────────────────────
if ($Status) {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
        Write-Status "Task '$TaskName' status: $($task.State)" "Green"
        Write-Status "Next run time: $($task.NextRunTime)" "Cyan"
        Write-Status "Task path: $($task.TaskPath)" "Cyan"
        Write-Status "Log file: $LogDir\service.log" "Cyan"

        # Check if ports are in use
        $backendPort = (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue).Count
        $frontendPort = (Get-NetTCPConnection -LocalPort 8501 -ErrorAction SilentlyContinue).Count
        if ($backendPort -gt 0) { Write-Status "Backend (port 8000): RUNNING" "Green" }
        else { Write-Status "Backend (port 8000): NOT RUNNING" "Red" }
        if ($frontendPort -gt 0) { Write-Status "Frontend (port 8501): RUNNING" "Green" }
        else { Write-Status "Frontend (port 8501): NOT RUNNING" "Red" }
    } else {
        Write-Status "Task '$TaskName' is NOT installed" "Red"
    }
    exit 0
}

# ── UNINSTALL ────────────────────────────────────────
if ($Uninstall) {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
        Write-Status "Task '$TaskName' removed successfully" "Green"
    } else {
        Write-Status "Task '$TaskName' was not installed" "Yellow"
    }

    # Kill any running processes
    Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*uvicorn*" -or $_.CommandLine -like "*streamlit*" } | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Status "Any running InvoiceFlow processes stopped" "Green"
    exit 0
}

# ── STOP NOW ────────────────────────────────────────
if ($StopNow) {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task -and $task.State -eq "Running") {
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        Write-Status "Task stopped" "Green"
    }
    # Kill processes on ports
    $p8000 = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess
    $p8501 = Get-NetTCPConnection -LocalPort 8501 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess
    foreach ($pid in ($p8000 + $p8501 | Select-Object -Unique)) {
        if ($pid) {
            Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue
            Write-Status "Killed process PID $pid" "Yellow"
        }
    }
    Write-Status "InvoiceFlow stopped" "Green"
    exit 0
}

# ── START NOW ────────────────────────────────────────
if ($StartNow) {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
        Start-ScheduledTask -TaskName $TaskName
        Write-Status "Task started. Waiting 8 seconds..." "Green"
        Start-Sleep -Seconds 8
        Write-Status "InvoiceFlow should be running now:" "Green"
        Write-Status "  Backend:  http://localhost:8000" "Cyan"
        Write-Status "  Frontend: http://localhost:8501" "Cyan"
    } else {
        Write-Status "Task not installed. Run install first." "Red"
    }
    exit 0
}

# ── INSTALL ──────────────────────────────────────────
Write-Status "================================================" "Green"
Write-Status "InvoiceFlow — Auto-Start Installer" "Green"
Write-Status "================================================" "Green"
Write-Status ""
Write-Status "Installing auto-start service for:" "Cyan"
Write-Status "  Backend:  http://localhost:8000" "White"
Write-Status "  Frontend: http://localhost:8501" "White"
Write-Status "  Work Dir: $WorkDir" "White"
Write-Status "  VENV:     $VenvPython" "White"
Write-Status ""

# Remove existing task if any
$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Status "Removing existing task..." "Yellow"
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
}

# Create the action: run the service batch file
$Action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$ScriptPath`"" -WorkingDirectory $WorkDir

# Trigger 1: On system startup (BEFORE user login — survives power cut!)
$TriggerStartup = New-ScheduledTaskTrigger -AtStartup

# Trigger 2: On user logon (covers user session scenarios)
$TriggerLogon = New-ScheduledTaskTrigger -AtLogOn

# Principal: Run as SYSTEM so it works even without user login
# This is the key to surviving power cuts!
$Principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

# Settings: extremely robust restart settings
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Days 0 -Hours 0 -Minutes 0) `
    -RestartCount 10 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -DisallowHardTerminate $false `
    -WakeToRun

# Register the task
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger @($TriggerStartup, $TriggerLogon) -Principal $Principal -Settings $Settings -Description "Auto-starts InvoiceFlow Invoice Approval System backend and frontend on system boot, and restarts them if they crash. Runs as SYSTEM to survive power cuts and user logouts." -Force | Out-Null

if ($?) {
    Write-Status "Task '$TaskName' created successfully!" "Green"
    Write-Status ""
    Write-Status "Your server will now:" "Cyan"
    Write-Status "  ✅ Auto-start on SYSTEM boot (survives power cut!)" "White"
    Write-Status "  ✅ Auto-start when user logs in" "White"
    Write-Status "  ✅ Auto-restart if backend/frontend crashes" "White"
    Write-Status "  ✅ Monitor health every 30 seconds" "White"
    Write-Status "  ✅ Run as SYSTEM (no login required)" "White"
    Write-Status ""
    Write-Status "Logs: C:\InvoiceFlow\logs\service.log" "Yellow"
    Write-Status ""
    Write-Status "Commands:" "Yellow"
    Write-Status "  Start now:   .\install_service.ps1 -StartNow" "White"
    Write-Status "  Stop now:    .\install_service.ps1 -StopNow" "White"
    Write-Status "  Check status:.\install_service.ps1 -Status" "White"
    Write-Status "  Remove:      .\install_service.ps1 -Uninstall" "White"
    Write-Status ""

    # Ask if they want to start now
    $response = Read-Host "Do you want to start the service now? (Y/N)"
    if ($response -match "^[Yy]") {
        Start-ScheduledTask -TaskName $TaskName
        Write-Status "Task started! Waiting 8 seconds..." "Green"
        Start-Sleep -Seconds 8
        Write-Status ""
        Write-Status "InvoiceFlow should be running:" "Green"
        Write-Status "  Backend:  http://localhost:8000" "Cyan"
        Write-Status "  Frontend: http://localhost:8501" "Cyan"
        Write-Status ""
        Write-Status "Check Task Scheduler > InvoiceFlow Global Auto-Start" "Yellow"
    }
} else {
    Write-Status "ERROR: Failed to create task!" "Red"
    pause
    exit 1
}
