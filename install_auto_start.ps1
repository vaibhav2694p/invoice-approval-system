# InvoiceFlow - Register Auto-Start Task in Windows Task Scheduler
# Run this script as Administrator (Right-click > Run as Administrator)

$TaskName = "InvoiceFlow Auto-Start Server"
$TaskDescription = "Auto-starts InvoiceFlow Backend and Frontend on system boot, and restarts them if they crash or network is restored."
$ScriptPath = "C:\InvoiceFlow\auto_start_server.ps1"

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "ERROR: Please run this script as Administrator!" -ForegroundColor Red
    Write-Host "Right-click PowerShell > Run as Administrator" -ForegroundColor Yellow
    pause
    exit 1
}

# Remove existing task if any
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

# Create action: run PowerShell with the auto-start script
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ScriptPath`""

# Trigger 1: On system startup
$TriggerStartup = New-ScheduledTaskTrigger -AtStartup

# Trigger 2: On workstation unlock (covers network reconnect scenarios)
$TriggerLogon = New-ScheduledTaskTrigger -AtLogOn

# Principal: Run as current user with highest privileges
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType ServiceAccount -RunLevel Highest

# Settings: restart on failure, run indefinitely
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew

# Register the task
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger @($TriggerStartup, $TriggerLogon) -Principal $Principal -Settings $Settings -Description $TaskDescription -Force

if ($?) {
    Write-Host "================================================" -ForegroundColor Green
    Write-Host " Task '$TaskName' created successfully!" -ForegroundColor Green
    Write-Host "================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Your server will now:" -ForegroundColor Cyan
    Write-Host "  1. Auto-start on system boot" -ForegroundColor White
    Write-Host "  2. Auto-start when you log in" -ForegroundColor White
    Write-Host "  3. Auto-restart if backend/frontend crashes" -ForegroundColor White
    Write-Host "  4. Wait for network before starting" -ForegroundColor White
    Write-Host ""
    Write-Host "Logs: C:\InvoiceFlow\logs\auto_start.log" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To test now: Start-ScheduledTask -TaskName '$TaskName'" -ForegroundColor Yellow
    Write-Host "To remove:   Unregister-ScheduledTask -TaskName '$TaskName'" -ForegroundColor Yellow
    Write-Host ""
    pause
} else {
    Write-Host "ERROR: Failed to create task!" -ForegroundColor Red
    pause
}
