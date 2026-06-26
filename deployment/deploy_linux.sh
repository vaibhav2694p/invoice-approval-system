#!/bin/bash
# InvoiceFlow - Linux Deployment
set -e

echo "=== Updating system ==="
sudo apt update && sudo apt upgrade -y

echo "=== Installing dependencies ==="
sudo apt install -y python3 python3-pip python3-venv nginx git ufw

sudo ufw allow OpenSSH
sudo ufw allow 8000/tcp
sudo ufw allow 80/tcp
sudo ufw --force enable

cd ~
if [ ! -d "invoice-approval-system" ]; then
    echo "Copy project: scp -r .../invoice-approval-system user@vm:~/"
    exit 1
fi
cd invoice-approval-system

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
echo ">>> Edit .env: nano .env"

sudo tee /etc/systemd/system/invoiceflow-backend.service > /dev/null <<EOF
[Unit]
Description=InvoiceFlow Invoice Backend
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/home/$USER/invoice-approval-system
Environment="PATH=/home/$USER/invoice-approval-system/venv/bin"
ExecStart=/home/$USER/invoice-approval-system/venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/systemd/system/invoiceflow-frontend.service > /dev/null <<EOF
[Unit]
Description=InvoiceFlow Frontend
After=network.target invoiceflow-backend.service

[Service]
Type=simple
User=$USER
WorkingDirectory=/home/$USER/invoice-approval-system
Environment="PATH=/home/$USER/invoice-approval-system/venv/bin"
Environment="BACKEND_BASE_URL=http://localhost:8000"
ExecStart=/home/$USER/invoice-approval-system/venv/bin/streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/nginx/sites-available/invoiceflow <<EOF
server {
    listen 80 default_server;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
    }

    location /auth/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host \$host; }
    location /invoices/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host \$host; proxy_set_header Authorization \$http_authorization; }
    location /admin/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host \$host; }
}
EOF

sudo ln -sf /etc/nginx/sites-available/invoiceflow /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

sudo systemctl daemon-reload
sudo systemctl enable invoiceflow-backend invoiceflow-frontend nginx
sudo systemctl start invoiceflow-backend invoiceflow-frontend
sudo systemctl reload nginx

echo "============================================"
echo "  InvoiceFlow deployed!"
echo "  Access: http://$(hostname -I | awk '{print $1}')"
echo "============================================"
