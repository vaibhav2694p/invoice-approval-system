import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Invoice Approval & Payment System"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-to-a-secure-random-key-32chars-min")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = "sqlite:///./invoice_system.db"

    COMPANY_NAME: str = "InvoiceFlow Systems"
    COMPANY_TAGLINE: str = "Invoice Management & Approval Workflow"
    COMPANY_ADDRESS: str = "123 Business Plaza, Suite 400, Tech City, TC 12345, USA"
    COMPANY_PHONE: str = "+1-555-0100"
    COMPANY_EMAIL: str = "info@example.com"
    COMPANY_WEBSITE: str = "https://example.com"
    LOGO_PATH: str = "assets/logo.png"

    APPROVER_EMAILS: str = "approver1@example.com,approver2@example.com"
    ACCOUNTANT_EMAIL: str = "accountant@example.com"

    GMAIL_CLIENT_ID: str = ""
    GMAIL_CLIENT_SECRET: str = ""
    GMAIL_REDIRECT_URI: str = "http://localhost:8000/auth/gmail/callback"

    OUTLOOK_CLIENT_ID: str = ""
    OUTLOOK_CLIENT_SECRET: str = ""
    OUTLOOK_TENANT_ID: str = "common"
    OUTLOOK_REDIRECT_URI: str = "http://localhost:8000/auth/outlook/callback"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@example.com"

    FRONTEND_BASE_URL: str = "http://localhost:8501"
    BACKEND_BASE_URL: str = "http://localhost:8000"


settings = Settings()

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(_ROOT, "uploads")
VOUCHER_DIR = os.path.join(_ROOT, "vouchers")
LOGO_ABS = os.path.join(_ROOT, settings.LOGO_PATH) if not os.path.isabs(settings.LOGO_PATH) else settings.LOGO_PATH

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(VOUCHER_DIR, exist_ok=True)
os.makedirs(os.path.dirname(LOGO_ABS) or ".", exist_ok=True)
