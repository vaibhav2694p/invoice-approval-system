# InvoiceFlow Invoice Approval System — Deployment Guide

## Overview

Deploy the InvoiceFlow Invoice Approval System on Hyper-V (Windows) with an Ubuntu Linux guest VM, served via Nginx on the local network.

---

## 1. Windows PowerShell Setup (Run as Administrator)

```powershell
# =============================================
# 1.1 Enable Hyper-V
# =============================================
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All
# Reboot when prompted.

# =============================================
# 1.2 Create Hyper-V Virtual Switch
# =============================================
New-VMSwitch -Name "InvoiceFlowNetwork" -NetAdapterName "Wi-Fi" -AllowManagementOS $true
# Use "Ethernet" instead of "Wi-Fi" if wired.

# =============================================
# 1.3 Download Ubuntu Server ISO
# =============================================
New-Item -ItemType Directory -Force -Path "C:\ISO"
Invoke-WebRequest -Uri "https://releases.ubuntu.com/24.04/ubuntu-24.04-live-server-amd64.iso" `
    -OutFile "C:\ISO\ubuntu-24.04-server.iso"

# =============================================
# 1.4 Create Virtual Machine
# =============================================
$vmName = "InvoiceFlowServer"
$vmPath = "C:\HyperV\$vmName"
New-Item -ItemType Directory -Force -Path $vmPath

New-VM -Name $vmName `
       -MemoryStartupBytes 4GB `
       -Generation 2 `
       -NewVHDPath "$vmPath\disk.vhdx" `
       -NewVHDSizeBytes 60GB `
       -SwitchName "InvoiceFlowNetwork"

Set-VMProcessor -VMName $vmName -Count 2
Set-VMMemory -VMName $vmName -StartupBytes 4GB -MinimumBytes 2GB -MaximumBytes 8GB

# =============================================
# 1.5 Attach ISO & Start VM
# =============================================
Add-VMDvdDrive -VMName $vmName -Path "C:\ISO\ubuntu-24.04-server.iso"
$dvd = Get-VMDvdDrive -VMName $vmName
Set-VMFirmware -VMName $vmName -FirstBootDevice $dvd
Start-VM -Name $vmName

Write-Host "Connect to the VM via Hyper-V Manager to complete Ubuntu installation."
```

### Ubuntu Installer Steps (inside the VM window)

| Step             | Setting                                   |
|------------------|-------------------------------------------|
| Language         | English                                   |
| Keyboard         | Your layout                               |
| Network          | DHCP (accept default)                     |
| Proxy            | (leave blank)                             |
| Mirror           | (default)                                 |
| Storage          | Use entire disk, set up LVM group (default) |
| Profile          | Your name, server name: `invoiceflow-server` |
| Username         | `invoiceflow` (or your choice)             |
| Password         | *(strong password)*                       |
| SSH Setup        | Check "Install OpenSSH server"            |
| Featured Snaps   | Uncheck all (skip)                        |
| Reboot           | When complete, login: `invoiceflow`         |

---

## 2. Linux Server Setup

### 2.1 First Login & Updates

```bash
# Find the VM's IP from the login banner, or run:
ip a | grep inet

# From your Windows machine, SSH into it:
ssh invoiceflow@<VM_IP>

# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3 python3-pip python3-venv nginx git ufw

# Verify versions
python3 --version
pip3 --version
nginx -v
```

### 2.2 Configure Firewall

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 8000/tcp
sudo ufw allow 8501/tcp
sudo ufw --force enable
sudo ufw status verbose
```

### 2.3 Set a Static IP (Optional but Recommended)

```bash
# Find your network interface name
ip link
# Usually something like enp1s0 or ens3

# Edit netplan config
sudo nano /etc/netplan/01-netcfg.yaml
```

Paste this (adjust interface name, IP, gateway, DNS):

```yaml
network:
  version: 2
  ethernets:
    enp1s0:
      dhcp4: no
      addresses:
        - 192.168.1.100/24
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]
```

```bash
sudo netplan apply
ip a
```

---

## 3. Application Deployment

### 3.1 Copy the Project to the Linux Server

On your **Windows machine** (from the project root):

```powershell
# From D:\New folder (2)\invoice-approval-system\
scp -r * invoiceflow@<VM_IP>:/home/invoiceflow/invoice-approval-system/
```

On **Linux** — verify it arrived:

```bash
ls -la ~/invoice-approval-system/
```

### 3.2 Set Up Virtual Environment & Install

```bash
cd ~/invoice-approval-system
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 Add InvoiceFlow Logo

```bash
# If you already copied it, it should be at: assets/logo.png
# If not, from Windows:
# scp "D:\New folder (2)\invoice-approval-system\assets\InvoiceFlow-Logo-R (2) (1).png" invoiceflow@<VM_IP>:/home/invoiceflow/invoice-approval-system/assets/logo.png

# Verify
ls -la assets/
```

### 3.4 Configure .env File

```bash
cp .env.example .env
nano .env
```

Update these values for production:

```ini
SECRET_KEY="generate-a-random-64-char-string"
DATABASE_URL="sqlite:///./invoice_system.db"
FRONTEND_BASE_URL="http://192.168.1.100"
BACKEND_BASE_URL="http://192.168.1.100:8000"
```

Generate a secret key:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 3.5 Test Services Manually

```bash
# Terminal 1 — Backend
cd ~/invoice-approval-system
source venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend (separate SSH session)
cd ~/invoice-approval-system
source venv/bin/activate
BACKEND_BASE_URL=http://localhost:8000 streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0

# Verify
curl http://localhost:8000/health
curl http://localhost:8501
```

---

## 4. Production Live Setup

### 4.1 Systemd Service — Backend

```bash
sudo tee /etc/systemd/system/invoiceflow-backend.service > /dev/null <<EOF
[Unit]
Description=InvoiceFlow Invoice Backend
After=network.target

[Service]
Type=simple
User=invoiceflow
WorkingDirectory=/home/invoiceflow/invoice-approval-system
Environment="PATH=/home/invoiceflow/invoice-approval-system/venv/bin"
ExecStart=/home/invoiceflow/invoice-approval-system/venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF
```

### 4.2 Systemd Service — Frontend

```bash
sudo tee /etc/systemd/system/invoiceflow-frontend.service > /dev/null <<EOF
[Unit]
Description=InvoiceFlow Frontend
After=network.target invoiceflow-backend.service

[Service]
Type=simple
User=invoiceflow
WorkingDirectory=/home/invoiceflow/invoice-approval-system
Environment="PATH=/home/invoiceflow/invoice-approval-system/venv/bin"
Environment="BACKEND_BASE_URL=http://localhost:8000"
ExecStart=/home/invoiceflow/invoice-approval-system/venv/bin/streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
EOF
```

### 4.3 Start Services

```bash
sudo systemctl daemon-reload
sudo systemctl enable invoiceflow-backend invoiceflow-frontend
sudo systemctl start invoiceflow-backend invoiceflow-frontend

# Check status
sudo systemctl status invoiceflow-backend --no-pager -l
sudo systemctl status invoiceflow-frontend --no-pager -l

# View logs
sudo journalctl -u invoiceflow-backend -f
sudo journalctl -u invoiceflow-frontend -f
```

### 4.4 Configure Nginx Reverse Proxy

```bash
sudo tee /etc/nginx/sites-available/invoiceflow > /dev/null <<'NGINX'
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
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /auth/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }

    location /invoices/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header Authorization $http_authorization;
    }

    location /admin/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }

    location /health {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }

    location /_stcore/stream {
        proxy_pass http://127.0.0.1:8501/_stcore/stream;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
}
NGINX

# Enable site
sudo ln -sf /etc/nginx/sites-available/invoiceflow /etc/nginx/sites-enabled/default

# Remove default if present
sudo rm -f /etc/nginx/sites-enabled/default.bak

# Test & reload
sudo nginx -t && sudo systemctl reload nginx
```

### 4.5 Final Restart

```bash
sudo systemctl restart invoiceflow-backend invoiceflow-frontend nginx
sudo systemctl status invoiceflow-backend invoiceflow-frontend nginx --no-pager -l
```

---

## 5. Access URLs

| Service       | URL                            |
|---------------|--------------------------------|
| Frontend      | http://192.168.1.100           |
| Backend API   | http://192.168.1.100:8000      |
| Health Check  | http://192.168.1.100/health    |
| Local (VM)    | http://localhost:8501           |

Replace `192.168.1.100` with your Linux server's actual IP.

---

## 6. Verification Commands

```bash
# From Linux VM itself
curl -s http://localhost/health | python3 -m json.tool
curl -s http://localhost:8000/docs | head -5
curl -s -o /dev/null -w "%{http_code}" http://localhost

# From another machine on the same network
curl -s http://192.168.1.100/health
```

### Check All Services

```bash
sudo systemctl is-active invoiceflow-backend invoiceflow-frontend nginx
# Should output: active active active
```

### Open Ports

```bash
sudo ss -tlnp | grep -E ':(80|8000|8501)'
```

---

## 7. Troubleshooting

### 7.1 Hyper-V Issues

| Problem                          | Solution                                                  |
|----------------------------------|-----------------------------------------------------------|
| Hyper-V won't enable             | Enable virtualization (VT-x/AMD-V) in BIOS                |
| VM won't start                   | Ensure Windows Hyper-V services are running               |
| No network in VM                 | Check switch binding; restart `vmms` service              |
| Slow VM                          | Allocate more CPU/RAM; ensure VM is on SSD                |

### 7.2 Ubuntu / App Issues

| Problem                              | Solution                                                   |
|--------------------------------------|------------------------------------------------------------|
| Port 80 already in use               | `sudo lsof -i :80` then `sudo systemctl stop <service>`    |
| Streamlit won't start                | Check `BACKEND_BASE_URL` env var; run manually to see error|
| 502 Bad Gateway (Nginx)              | Ensure backend/frontend services are running               |
| WebSocket errors (Streamlit)         | Check `/_stcore/stream` location in Nginx config           |
| Database locked (sqlite)             | Use absolute path in `.env`: `DATABASE_URL=sqlite:////home/invoiceflow/invoice-approval-system/invoice_system.db` |
| Permission denied (uploads/)         | `sudo chown -R invoiceflow:invoiceflow ~/invoice-approval-system` |
| Firewall blocking access             | `sudo ufw status` — ensure rules are correct               |
| Can't access from other PCs          | Windows firewall may block; add inbound rule for port 80   |

### 7.3 Windows Firewall (for LAN Access)

```powershell
# Run as Administrator on Windows
New-NetFirewallRule -DisplayName "InvoiceFlow HTTP" `
    -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow
```

---

## 8. Demo Accounts

| Role       | Email                        | Password  |
|------------|------------------------------|-----------|
| Admin      | admin@example.com    | admin123  |
| Uploader   | uploader@example.com | demo123   |
| Approver   | approver1@example.com   | demo123   |
| Approver   | approver2@example.com | demo123   |
| Accountant | accountant@example.com          | demo123   |

---

## 9. Quick Reference

### Windows (PowerShell — Admin)

```powershell
# One-time VM creation
.\deployment\setup_hyperv.ps1

# Copy project to VM (after Ubuntu install)
scp -r * invoiceflow@<VM_IP>:/home/invoiceflow/invoice-approval-system/
```

### Linux (SSH into VM)

```bash
# One-time deployment
chmod +x deployment/deploy_linux.sh
./deployment/deploy_linux.sh

# After manual .env edit, start services
sudo systemctl daemon-reload
sudo systemctl enable --now invoiceflow-backend invoiceflow-frontend
sudo systemctl restart nginx
```

---

Your InvoiceFlow Invoice Approval System is now live on your local network.
