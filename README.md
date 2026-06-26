# Invoice Approval & Payment System

Multi-role invoice workflow with branded emails, audit trail, and PDF voucher generation.

## Quick Start (Windows Local)

```powershell
cd "invoice-approval-system"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env

# Place your logo at: assets/logo.png

# Terminal 1
python run.py backend

# Terminal 2
python run.py frontend
```

Open: http://localhost:8501

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@example.com | admin123 |
| Uploader | uploader@example.com | demo123 |
| Approver | approver1@example.com | demo123 |
| Approver | approver2@example.com | demo123 |
| Accountant | accountant@example.com | demo123 |

> **Security Note:** Change all demo passwords before production use.

## Status Flow

```
Uploaded → Pending Approval → Approved → Sent to Accountant → Payment Done → Voucher
                                    ↘
                                      Rejected → Returned to Uploader
```

## Run End-to-End Test

```bash
python test_workflow.py
```

## Branding

Place your company logo at `assets/logo.png`. It appears on:
- Login page
- Dashboard header
- Sidebar
- Email templates
- Payment Voucher PDF
- Reports page
- Footer

## Deployment

See `deployment/` folder for Hyper-V and Linux deployment scripts.

## Security Notes

- Change `SECRET_KEY` in `.env` to a strong random string before production
- Configure SMTP or OAuth credentials in `.env` for email delivery
- Use HTTPS in production
- Restrict CORS origins to your actual frontend domain
- Remove demo accounts before production use

## Author

**Vaibhav**

Licensed under MIT License.
