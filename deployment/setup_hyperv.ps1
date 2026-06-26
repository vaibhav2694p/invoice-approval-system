# InvoiceFlow Invoice System - Hyper-V Deployment
# Run this script as Administrator

Write-Host "=== Step 1: Enable Hyper-V ===" -ForegroundColor Cyan
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All -NoRestart

Write-Host "=== Step 2: Create directories ===" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path "C:\HyperV\InvoiceFlowServer" | Out-Null
New-Item -ItemType Directory -Force -Path "C:\ISO" | Out-Null

Write-Host "=== Step 3: Download Ubuntu Server 24.04 ISO ===" -ForegroundColor Cyan
$isoPath = "C:\ISO\ubuntu-24.04-server.iso"
if (-not (Test-Path $isoPath)) {
    Write-Host "Downloading (this may take a while)..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri "https://releases.ubuntu.com/24.04/ubuntu-24.04-live-server-amd64.iso" -OutFile $isoPath -UseBasicParsing
} else {
    Write-Host "ISO already downloaded" -ForegroundColor Green
}

Write-Host "=== Step 4: Find network adapter ===" -ForegroundColor Cyan
$adapter = Get-NetAdapter | Where-Object { $_.Status -eq "Up" -and $_.Name -notlike "vEthernet*" } | Select-Object -First 1
Write-Host "Using adapter: $($adapter.Name)" -ForegroundColor Yellow

Write-Host "=== Step 5: Create virtual switch ===" -ForegroundColor Cyan
$existingSwitch = Get-VMSwitch -Name "InvoiceFlowNetwork" -ErrorAction SilentlyContinue
if (-not $existingSwitch) {
    New-VMSwitch -Name "InvoiceFlowNetwork" -NetAdapterName $adapter.Name -AllowManagementOS $true
    Write-Host "Switch created" -ForegroundColor Green
} else {
    Write-Host "Switch already exists" -ForegroundColor Green
}

Write-Host "=== Step 6: Create Virtual Machine ===" -ForegroundColor Cyan
$vm = Get-VM -Name "InvoiceFlowServer" -ErrorAction SilentlyContinue
if (-not $vm) {
    New-VM -Name "InvoiceFlowServer" `
           -MemoryStartupBytes 4GB `
           -Generation 2 `
           -NewVHDPath "C:\HyperV\InvoiceFlowServer\disk.vhdx" `
           -NewVHDSizeBytes 60GB `
           -SwitchName "InvoiceFlowNetwork"
    
    Set-VMProcessor -VMName "InvoiceFlowServer" -Count 2
    Set-VMMemory -VMName "InvoiceFlowServer" -StartupBytes 4GB -MinimumBytes 2GB -MaximumBytes 8GB
    Write-Host "VM created" -ForegroundColor Green
} else {
    Write-Host "VM already exists" -ForegroundColor Yellow
}

Write-Host "=== Step 7: Attach ISO and configure boot ===" -ForegroundColor Cyan
$dvd = Get-VMDvdDrive -VMName "InvoiceFlowServer" -ErrorAction SilentlyContinue
if (-not $dvd.Path -or $dvd.Path -ne $isoPath) {
    Remove-VMDvdDrive -VMName "InvoiceFlowServer" -ErrorAction SilentlyContinue
    Add-VMDvdDrive -VMName "InvoiceFlowServer" -Path $isoPath
    $dvd = Get-VMDvdDrive -VMName "InvoiceFlowServer"
    Set-VMFirmware -VMName "InvoiceFlowServer" -FirstBootDevice $dvd
}
Write-Host "ISO attached" -ForegroundColor Green

Write-Host "=== Step 8: Start VM ===" -ForegroundColor Cyan
Start-VM -Name "InvoiceFlowServer"

Write-Host "`n=== SUMMARY ===" -ForegroundColor Magenta
Get-VM -Name "InvoiceFlowServer" | Format-Table Name, State, CPUUsage, MemoryAssigned, Status
Write-Host "`n=== NEXT STEPS ===" -ForegroundColor Magenta
Write-Host "1. Open Hyper-V Manager" -ForegroundColor White
Write-Host "2. Right-click InvoiceFlowServer -> Connect" -ForegroundColor White
Write-Host "3. Install Ubuntu Server with these settings:" -ForegroundColor White
Write-Host "   - Username: invoiceflow" -ForegroundColor White
Write-Host "   - Server name: invoiceflow-server" -ForegroundColor White
Write-Host "   - Check 'Install OpenSSH server'" -ForegroundColor White
Write-Host "4. After install, run: ip a  (to get the VM IP)" -ForegroundColor White
Write-Host "5. SSH from Windows: ssh invoiceflow@<VM_IP>" -ForegroundColor White
