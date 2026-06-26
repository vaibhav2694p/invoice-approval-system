"""Email delivery with OAuth + SMTP fallback + branded InvoiceFlow templates."""
import os
import smtplib
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import Optional
from sqlalchemy.orm import Session

import httpx
from .config import settings
from .models import UserDB


# ====================== Gmail API ======================
def send_email_via_gmail_oauth(access_token: str, to: str, subject: str,
                                body_html: str, attachments: list = None) -> tuple:
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from email.mime.multipart import MIMEMultipart as MM
        from email.mime.text import MIMEText as MT
        from email.mime.base import MIMEBase as MB
        from email import encoders as EN

        creds = Credentials(token=access_token)
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)

        msg = MM()
        msg["to"] = to
        msg["subject"] = subject
        msg.attach(MT(body_html, "html"))

        for fp in (attachments or []):
            if not os.path.exists(fp):
                continue
            with open(fp, "rb") as f:
                part = MB("application", "octet-stream")
                part.set_payload(f.read())
            EN.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(fp)}"')
            msg.attach(part)

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return True, sent.get("id", "sent")
    except Exception as e:
        return False, str(e)


# ====================== Outlook Graph ======================
def send_email_via_outlook_oauth(access_token: str, to: str, subject: str,
                                  body_html: str, attachments: list = None) -> tuple:
    try:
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


# ====================== SMTP ======================
def _smtp_send(to: str, subject: str, body_html: str, attachments: list = None) -> tuple:
    try:
        msg = MIMEMultipart()
        msg["From"] = f"InvoiceFlow Invoice Approval System <{settings.SMTP_FROM}>"
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body_html, "html"))
        for fp in (attachments or []):
            if not os.path.exists(fp):
                continue
            with open(fp, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(fp)}"')
            msg.attach(part)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as s:
            s.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.sendmail(settings.SMTP_FROM, [to], msg.as_string())
        return True, "smtp:sent"
    except Exception as e:
        return False, f"smtp:{e}"


def send_email(db: Session, sender_user: Optional[UserDB], to: str, subject: str,
               body_html: str, attachments: list = None) -> tuple:
    if sender_user:
        if sender_user.gmail_access_token:
            ok, info = send_email_via_gmail_oauth(sender_user.gmail_access_token, to, subject, body_html, attachments)
            if ok:
                return True, f"gmail:{info}"
        if sender_user.outlook_access_token:
            ok, info = send_email_via_outlook_oauth(sender_user.outlook_access_token, to, subject, body_html, attachments)
            if ok:
                return True, f"outlook:{info}"
    return _smtp_send(to, subject, body_html, attachments)


# ====================== Branded HTML wrapper ======================
BRAND_BLUE = "#0a2540"
BRAND_LIGHT = "#1e4a7a"
BRAND_ACCENT = "#3b82c4"
BRAND_GREY = "#64748b"
BRAND_BG = "#f6f9fc"


def _wrap(title: str, body: str, action_buttons: str = "") -> str:
    return f"""
    <!DOCTYPE html>
    <html><head><meta charset="utf-8"></head>
    <body style="margin:0;padding:0;background:{BRAND_BG};font-family:'Segoe UI',Arial,sans-serif;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:{BRAND_BG};padding:24px 0;">
        <tr><td align="center">
          <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,0.06);">
            <tr><td style="background:{BRAND_BLUE};padding:24px 32px;">
              <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:600;letter-spacing:0.5px;">
                {settings.COMPANY_NAME}
              </h1>
              <div style="color:#a8c4e0;font-size:12px;margin-top:4px;letter-spacing:1px;">
                {settings.COMPANY_TAGLINE.upper()}
              </div>
            </td></tr>
            <tr><td style="padding:28px 32px;color:#1f2937;">
              <h2 style="margin:0 0 16px 0;color:{BRAND_BLUE};font-size:18px;">{title}</h2>
              {body}
              {action_buttons}
            </td></tr>
            <tr><td style="background:#f1f5f9;padding:16px 32px;border-top:1px solid #e2e8f0;">
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="color:{BRAND_GREY};font-size:11px;line-height:1.6;">
                    <strong style="color:{BRAND_BLUE};">{settings.COMPANY_NAME}</strong><br>
                    {settings.COMPANY_ADDRESS}<br>
                    Phone: {settings.COMPANY_PHONE} &middot; Email: {settings.COMPANY_EMAIL}<br>
                    <a href="{settings.COMPANY_WEBSITE}" style="color:{BRAND_ACCENT};text-decoration:none;">{settings.COMPANY_WEBSITE}</a>
                  </td>
                </tr>
              </table>
            </td></tr>
          </table>
          <div style="color:{BRAND_GREY};font-size:10px;margin-top:16px;text-align:center;">
            This is an automated message from InvoiceFlow Invoice Approval System.
          </div>
        </td></tr>
      </table>
    </body></html>
    """


def _action_buttons(approve_url: str = "", reject_url: str = "") -> str:
    if not (approve_url or reject_url):
        return ""
    return f"""
    <table cellpadding="0" cellspacing="0" style="margin-top:24px;">
      <tr>
        {f'<td style="padding-right:8px;"><a href="{approve_url}" style="background:#16a34a;color:#fff;padding:12px 28px;text-decoration:none;border-radius:6px;font-weight:600;display:inline-block;">✓ APPROVE</a></td>' if approve_url else ""}
        {f'<td><a href="{reject_url}" style="background:#dc2626;color:#fff;padding:12px 28px;text-decoration:none;border-radius:6px;font-weight:600;display:inline-block;">✕ REJECT</a></td>' if reject_url else ""}
      </tr>
    </table>
    """


def _invoice_table(invoice, download_link: str = "") -> str:
    gross = invoice.amount + (invoice.gst_tax_amount or 0)
    net = gross - (invoice.tds_amount or 0)
    rows = f"""
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;width:40%;">Vendor Name</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-weight:600;">{invoice.vendor_name}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Invoice Number</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-weight:600;">{invoice.invoice_number}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Voucher Number</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;">{invoice.voucher_number}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Invoice Date</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;">{invoice.invoice_date.strftime('%d %b %Y')}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Due Date</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-weight:600;color:#dc2626;">{invoice.due_date.strftime('%d %b %Y')}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Invoice Amount</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-weight:600;">₹{invoice.amount:,.2f}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">GST ({invoice.gst_tax_percent}%)</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;">₹{invoice.gst_tax_amount:,.2f}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;font-weight:600;background:#f8fafc;">Gross Amount</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-weight:700;background:#f8fafc;">₹{gross:,.2f}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#dc2626;">TDS ({invoice.tds_percent}%)</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#dc2626;">-₹{invoice.tds_amount:,.2f}</td></tr>
      <tr><td style="padding:10px 12px;color:#0a2540;font-weight:800;font-size:15px;background:#f0f4f8;">Net Payable</td><td style="padding:10px 12px;font-weight:800;font-size:15px;color:#0a2540;background:#f0f4f8;">₹{net:,.2f}</td></tr>
    """
    if invoice.notes:
        rows += f'<tr><td style="padding:8px 12px;color:#64748b;">Notes</td><td style="padding:8px 12px;">{invoice.notes}</td></tr>'
    if download_link:
        rows += f'<tr><td style="padding:12px;color:#64748b;">Attachment</td><td style="padding:12px;"><a href="{download_link}" style="color:{BRAND_ACCENT};text-decoration:none;font-weight:600;">📎 Download Invoice Attachment</a></td></tr>'

    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #e5e7eb;border-radius:6px;overflow:hidden;margin:16px 0;">
      {rows}
    </table>
    """


# ====================== Email Templates ======================
def template_to_approvers(invoice, download_link: str, approve_url: str, reject_url: str,
                          uploader_name: str = "", uploader_email: str = "") -> str:
    upload_date = invoice.created_at.strftime('%d %b %Y, %I:%M %p') if invoice.created_at else ""
    uploader_section = f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #e5e7eb;border-radius:6px;overflow:hidden;margin:16px 0;background:#f8fafc;">
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;width:40%;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:0.3px;background:#f1f5f9;">Uploader Information</td><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;background:#f1f5f9;"></td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Uploaded By</td><td style="padding:8px 12px;font-weight:600;">{uploader_name or '—'}</td></tr>
      <tr><td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;color:#64748b;">Uploader Email</td><td style="padding:8px 12px;">{uploader_email or '—'}</td></tr>
      <tr><td style="padding:8px 12px;color:#64748b;">Upload Date</td><td style="padding:8px 12px;">{upload_date}</td></tr>
    </table>
    """
    body = f"""
    <p style="margin:0 0 12px 0;">A new invoice has been uploaded and is awaiting your approval.</p>
    {uploader_section}
    {_invoice_table(invoice, download_link)}
    <p style="margin:16px 0 0 0;color:#475569;font-size:13px;">
      Please review the details above and take action by clicking the appropriate button below.
    </p>
    """
    return _wrap("📋 New Invoice — Action Required", body, _action_buttons(approve_url, reject_url))


def template_to_accountant(invoice, download_link: str, approval_comments: str) -> str:
    body = f"""
    <p style="margin:0 0 12px 0;">An invoice has been <strong style="color:#16a34a;">APPROVED</strong> and is ready for payment processing.</p>
    {_invoice_table(invoice, download_link)}

    <div style="background:#f0fdf4;border-left:4px solid #16a34a;padding:14px 18px;border-radius:4px;margin:16px 0;">
      <div style="color:#166534;font-weight:600;font-size:13px;margin-bottom:6px;">APPROVAL COMMENTS</div>
      <div style="color:#1f2937;font-size:14px;">{approval_comments or 'No additional comments'}</div>
    </div>

    <div style="background:#eff6ff;border-left:4px solid {BRAND_ACCENT};padding:14px 18px;border-radius:4px;margin:16px 0;">
      <div style="color:{BRAND_BLUE};font-weight:600;font-size:13px;margin-bottom:6px;">PAYMENT PROCESSING INSTRUCTIONS</div>
      <ol style="margin:6px 0 0 18px;padding:0;color:#1f2937;font-size:13px;line-height:1.8;">
        <li>Verify vendor details and invoice authenticity.</li>
        <li>Process payment via NEFT/RTGS/Bank Transfer as per company policy.</li>
        <li>Record transaction reference, payment date, mode, and amount paid.</li>
        <li>Upload payment proof (bank receipt / confirmation).</li>
        <li>Generate and archive the Payment Voucher PDF for records.</li>
      </ol>
    </div>
    """
    return _wrap("✅ Invoice Approved — Payment Required", body)


def template_rejected_to_uploader(invoice, rejection_reason: str) -> str:
    body = f"""
    <p style="margin:0 0 12px 0;">Your invoice has been <strong style="color:#dc2626;">REJECTED</strong> and returned for your review.</p>
    {_invoice_table(invoice)}

    <div style="background:#fef2f2;border-left:4px solid #dc2626;padding:14px 18px;border-radius:4px;margin:16px 0;">
      <div style="color:#991b1b;font-weight:600;font-size:13px;margin-bottom:6px;">REJECTION REASON</div>
      <div style="color:#1f2937;font-size:14px;">{rejection_reason}</div>
    </div>

    <p style="margin:16px 0 0 0;color:#475569;font-size:13px;">
      Please review the reason, make the necessary corrections, and re-submit the invoice if appropriate.
    </p>
    """
    return _wrap("❌ Invoice Rejected", body)


def template_payment_done(invoice, accountant_email: str, voucher_link: str = "") -> str:
    body = f"""
    <p style="margin:0 0 12px 0;">Payment for the following invoice has been <strong style="color:#16a34a;">PROCESSED</strong>.</p>
    {_invoice_table(invoice)}

    <div style="background:#f0fdf4;border-left:4px solid #16a34a;padding:14px 18px;border-radius:4px;margin:16px 0;">
      <table width="100%" cellpadding="0" cellspacing="0">
        <tr><td style="padding:4px 0;color:#64748b;font-size:13px;width:40%;">Paid Amount</td><td style="padding:4px 0;font-weight:600;font-size:15px;color:#16a34a;">₹{invoice.paid_amount:,.2f}</td></tr>
        <tr><td style="padding:4px 0;color:#64748b;font-size:13px;">Payment Mode</td><td style="padding:4px 0;font-weight:600;">{invoice.payment_mode}</td></tr>
        <tr><td style="padding:4px 0;color:#64748b;font-size:13px;">Transaction #</td><td style="padding:4px 0;font-weight:600;">{invoice.transaction_number}</td></tr>
        <tr><td style="padding:4px 0;color:#64748b;font-size:13px;">Paid By</td><td style="padding:4px 0;">{accountant_email}</td></tr>
      </table>
    </div>

    {f'<p style="text-align:center;margin-top:20px;"><a href="{voucher_link}" style="background:{BRAND_BLUE};color:#fff;padding:12px 28px;text-decoration:none;border-radius:6px;font-weight:600;display:inline-block;">📄 DOWNLOAD PAYMENT VOUCHER</a></p>' if voucher_link else ""}
    """
    return _wrap("💰 Payment Processed", body)


def get_approver_emails() -> list:
    return [e.strip() for e in settings.APPROVER_EMAILS.split(",") if e.strip()]


def get_accountant_email() -> str:
    return settings.ACCOUNTANT_EMAIL
