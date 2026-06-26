# InvoiceFlow - Full VM Deployment Script
# Run this as Administrator on Windows

param(
    [string]$VmName = "InvoiceFlowServer",
    [string]$VmIP = "192.168.1.58",
    [string]$Username = "invoiceflow",
    [string]$Password = "safe123"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = "D:\New folder (2)\invoice-approval-system"

# ============================================================
# 1. Check VM is running
# ============================================================
Write-Host "=== Checking VM ===" -ForegroundColor Cyan
$vm = Get-VM -Name $VmName -ErrorAction SilentlyContinue
if (-not $vm) { Write-Host "VM '$VmName' not found!" -ForegroundColor Red; exit 1 }
if ($vm.State -ne "Running") { Start-VM -Name $VmName; Start-Sleep -Seconds 10 }
Write-Host "VM is running" -ForegroundColor Green

# ============================================================
# 2. Wait for SSH to be ready
# ============================================================
Write-Host "=== Waiting for SSH on $VmIP:22 ===" -ForegroundColor Cyan
$timeout = 120
$elapsed = 0
while ($elapsed -lt $timeout) {
    try {
        $socket = New-Object System.Net.Sockets.TcpClient
        $async = $socket.BeginConnect($VmIP, 22, $null, $null)
        if ($async.AsyncWaitHandle.WaitOne(2000)) {
            if ($socket.Connected) {
                $socket.EndConnect($async); $socket.Close()
                Write-Host "SSH ready after ${elapsed}s" -ForegroundColor Green
                break
            }
        }
        $socket.Close()
    } catch {}
    Start-Sleep -Seconds 3
    $elapsed += 3
    Write-Host "  Waiting... ${elapsed}s" -ForegroundColor Yellow
}
if ($elapsed -ge $timeout) { Write-Host "SSH not ready. Check VM console." -ForegroundColor Red; exit 1 }

# ============================================================
# 3. Install SSH key & configure VM
# ============================================================
Write-Host "=== Installing SSH key ===" -ForegroundColor Cyan
$keyPath = "$env:USERPROFILE\.ssh\id_ed25519_invoiceflow"
if (-not (Test-Path "$keyPath.pub")) {
    ssh-keygen -t ed25519 -f $keyPath -N '""' -C "invoiceflow-deployment"
}
$pubkey = Get-Content "$keyPath.pub" -Raw

# Use sshpass via temp script to send password for initial key install
$sshSetup = @"
ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 `"$Username@$VmIP`" "mkdir -p ~/.ssh && echo '$pubkey' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && echo SSH_KEY_INSTALLED"
"@

# Try key first, then fallback to password
$result = ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 -i "$keyPath" "$Username@$VmIP" "echo KEY_WORKS" 2>$null
if ($result -ne "KEY_WORKS") {
    Write-Host "Key not installed yet. Installing via password..." -ForegroundColor Yellow
    # Try with psexec or other method
    & "ssh" -o StrictHostKeyChecking=no -o ConnectTimeout=10 "$Username@$VmIP" "mkdir -p ~/.ssh && echo '$pubkey' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
    Start-Sleep -Seconds 2
}

# ============================================================
# 4. Copy project files to VM
# ============================================================
Write-Host "=== Copying project files ===" -ForegroundColor Cyan
ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 "$Username@$VmIP" "mkdir -p ~/invoice-approval-system"

# Use robocopy via mapped drive, or use SCP
$session = New-PSSession -HostName $VmIP -UserName $Username -KeyFilePath "$keyPath" -ErrorAction SilentlyContinue
if ($session) {
    Copy-Item -Path "$ProjectRoot\*" -Destination "~/invoice-approval-system/" -ToSession $session -Recurse -Force
    Remove-PSSession $session
    Write-Host "Files copied via PSSession" -ForegroundColor Green
} else {
    # Fallback: use scp
    Write-Host "PSSession failed, using SCP..." -ForegroundColor Yellow
    & "scp" -o StrictHostKeyChecking=no -r "$ProjectRoot\." "$Username@$VmIP":~/invoice-approval-system/
}

# ============================================================
# 5. Run deployment script on VM
# ============================================================
Write-Host "=== Running deployment on VM ===" -ForegroundColor Cyan
$deployScript = @'
set -e
cd ~/invoice-approval-system

# Update system
sudo apt update && sudo apt upgrade -y

# Install packages
sudo apt install -y python3 python3-pip python3-venv nginx ufw

# Firewall
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 8000/tcp
sudo ufw --force enable

# Python setup
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Config
cp -n .env.example .env || true
sed -i "s|FRONTEND_BASE_URL=.*|FRONTEND_BASE_URL=http://'"$VmIP"'|" .env
sed -i "s|BACKEND_BASE_URL=.*|BACKEND_BASE_URL=http://'"$VmIP"':8000|" .env

# Systemd backend
sudo tee /etc/systemd/system/invoiceflow-backend.service > /dev/null <<SVC
[Unit]
Description=InvoiceFlow Backend
After=network.target
[Service]
Type=simple
User='"$USER"'
WorkingDirectory=/home/'"$USER"'/invoice-approval-system
Environment="PATH=/home/'"$USER"'/invoice-approval-system/venv/bin"
ExecStart=/home/'"$USER"'/invoice-approval-system/venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
Restart=always
[Install]
WantedBy=multi-user.target
SVC

# Systemd frontend
sudo tee /etc/systemd/system/invoiceflow-frontend.service > /dev/null <<SVC
[Unit]
Description=InvoiceFlow Frontend
After=network.target invoiceflow-backend.service
[Service]
Type=simple
User='"$USER"'
WorkingDirectory=/home/'"$USER"'/invoice-approval-system
Environment="PATH=/home/'"$USER"'/invoice-approval-system/venv/bin"
Environment="BACKEND_BASE_URL=http://localhost:8000"
ExecStart=/home/'"$USER"'/invoice-approval-system/venv/bin/streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0
Restart=always
[Install]
WantedBy=multi-user.target
SVC

# Nginx
sudo tee /etc/nginx/sites-available/invoiceflow > /dev/null <<'NGX'
server {
    listen 80 default_server;
    server_name _;
    client_max_body_size 50M;
    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
    location /auth/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; }
    location /invoices/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; }
    location /health { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host; }
    location /_stcore/stream {
        proxy_pass http://127.0.0.1:8501/_stcore/stream;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
}
NGX

sudo ln -sf /etc/nginx/sites-available/invoiceflow /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

# Start services
sudo systemctl daemon-reload
sudo systemctl enable --now invoiceflow-backend invoiceflow-frontend
sudo systemctl restart nginx

echo "DEPLOYMENT_COMPLETE"
echo "Frontend: http://'"$VmIP"'"
echo "Backend:  http://'"$VmIP"':8000"
'@

$result = ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 "$Username@$VmIP" "bash -s" << $deployScript
Write-Host "Deployment result: $result"

# ============================================================
# 6. Verify
# ============================================================
Write-Host "=== Verification ===" -ForegroundColor Cyan
ssh -o StrictHostKeyChecking=no "$Username@$VmIP" "curl -s http://localhost/health"
ssh -o StrictHostKeyChecking=no "$Username@$VmIP" "sudo systemctl is-active invoiceflow-backend invoiceflow-frontend nginx"

Write-Host "============================================" -ForegroundColor Magenta
Write-Host "  DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "  Frontend: http://$VmIP" -ForegroundColor Green
Write-Host "  Backend:  http://$VmIP`:8000" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Magenta
