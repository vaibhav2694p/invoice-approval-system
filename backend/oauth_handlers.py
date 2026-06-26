"""Gmail and Outlook OAuth helpers."""
import os
import base64
from typing import Optional, Tuple
from urllib.parse import urlencode
import httpx
from .config import settings


# ====================== Gmail ======================
def get_gmail_auth_url(state: str) -> str:
    if not settings.GMAIL_CLIENT_ID:
        return ""
    params = {
        "client_id": settings.GMAIL_CLIENT_ID,
        "redirect_uri": settings.GMAIL_REDIRECT_URI,
        "response_type": "code",
        "scope": "https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/userinfo.email",
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


def exchange_gmail_code(code: str) -> Optional[dict]:
    if not settings.GMAIL_CLIENT_ID:
        return None
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "client_id": settings.GMAIL_CLIENT_ID,
        "client_secret": settings.GMAIL_CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": settings.GMAIL_REDIRECT_URI,
    }
    r = httpx.post(token_url, data=data, timeout=30)
    return r.json() if r.status_code == 200 else None


def send_email_via_gmail_oauth(access_token: str, to: str, subject: str,
                                body_html: str, attachments: list = None) -> Tuple[bool, str]:
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText
        from email.mime.base import MIMEBase
        from email import encoders

        creds = Credentials(token=access_token)
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)

        msg = MIMEMultipart()
        msg["to"] = to
        msg["subject"] = subject
        msg.attach(MIMEText(body_html, "html"))

        for filepath in (attachments or []):
            if not os.path.exists(filepath):
                continue
            with open(filepath, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(filepath)}"')
            msg.attach(part)

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return True, sent.get("id", "sent")
    except Exception as e:
        return False, str(e)


# ====================== Outlook ======================
def get_outlook_auth_url(state: str) -> str:
    if not settings.OUTLOOK_CLIENT_ID:
        return ""
    params = {
        "client_id": settings.OUTLOOK_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": settings.OUTLOOK_REDIRECT_URI,
        "response_mode": "query",
        "scope": "openid profile email Mail.Send offline_access",
        "state": state,
    }
    base = f"https://login.microsoftonline.com/{settings.OUTLOOK_TENANT_ID}/oauth2/v2.0/authorize"
    return f"{base}?{urlencode(params)}"


def exchange_outlook_code(code: str) -> Optional[dict]:
    if not settings.OUTLOOK_CLIENT_ID:
        return None
    token_url = f"https://login.microsoftonline.com/{settings.OUTLOOK_TENANT_ID}/oauth2/v2.0/token"
    data = {
        "client_id": settings.OUTLOOK_CLIENT_ID,
        "client_secret": settings.OUTLOOK_CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": settings.OUTLOOK_REDIRECT_URI,
    }
    r = httpx.post(token_url, data=data, timeout=30)
    return r.json() if r.status_code == 200 else None


def send_email_via_outlook_oauth(access_token: str, to: str, subject: str,
                                  body_html: str, attachments: list = None) -> Tuple[bool, str]:
    try:
        import base64
        attachments_payload = []
        for fp in (attachments or []):
            if not os.path.exists(fp):
                continue
            with open(fp, "rb") as f:
                content_b64 = base64.b64encode(f.read()).decode()
            attachments_payload.append({
                "@odata.type": "#microsoft.graph.fileAttachment",
                "name": os.path.basename(fp),
                "contentType": "application/octet-stream",
                "contentBytes": content_b64,
            })

        payload = {
            "message": {
                "subject": subject,
                "body": {"contentType": "HTML", "content": body_html},
                "toRecipients": [{"emailAddress": {"address": to}}],
                "attachments": attachments_payload,
            },
            "saveToSentItems": "true",
        }
        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
        r = httpx.post("https://graph.microsoft.com/v1.0/me/sendMail",
                       json=payload, headers=headers, timeout=30)
        if r.status_code in (202, 200):
            return True, "sent"
        return False, f"{r.status_code}: {r.text}"
    except Exception as e:
        return False, str(e)
