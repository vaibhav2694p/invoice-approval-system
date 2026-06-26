"""Secure one-click email approval / rejection with signed single-use tokens."""
import os
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from .config import settings
from .database import get_db
from .models import EmailActionTokenDB, InvoiceDB, InvoiceStatus, UserDB, UserRole
from . import workflows, emails

router = APIRouter(prefix="/email-action", tags=["Email Actions"])

CONFIRMATION_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — InvoiceFlow</title>
<style>
body{{margin:0;padding:0;background:#f6f9fc;font-family:'Segoe UI',Arial,sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;}}
.card{{background:#fff;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,0.08);padding:40px;max-width:480px;width:90%;text-align:center;}}
.icon{{font-size:64px;margin-bottom:16px;}}
h1{{margin:0 0 8px;color:#0a2540;font-size:24px;}}
p{{color:#475569;font-size:14px;line-height:1.6;margin:8px 0;}}
.detail{{background:#f8fafc;border-radius:8px;padding:16px;margin:20px 0;text-align:left;font-size:13px;color:#1f2937;}}
.detail strong{{color:#0a2540;}}
.footer{{color:#94a3b8;font-size:11px;margin-top:24px;}}
</style></head>
<body><div class="card">
<div class="icon">{icon}</div>
<h1>{title}</h1>
{body}
<div class="footer">InvoiceFlow Invoice Approval System</div>
</div></body></html>"""

REJECT_FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reject Invoice — InvoiceFlow</title>
<style>
body{{margin:0;padding:0;background:#f6f9fc;font-family:'Segoe UI',Arial,sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;}}
.card{{background:#fff;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,0.08);padding:40px;max-width:480px;width:90%;}}
h1{{margin:0 0 8px;color:#0a2540;font-size:22px;}}
p{{color:#475569;font-size:14px;margin:8px 0;}}
label{{display:block;margin-top:16px;font-weight:600;color:#0a2540;font-size:13px;}}
textarea{{width:100%;min-height:100px;padding:12px;border:1.5px solid #e2e8f0;border-radius:8px;font-size:14px;margin-top:6px;box-sizing:border-box;}}
button{{background:#dc2626;color:#fff;border:none;border-radius:8px;padding:14px 28px;font-size:15px;font-weight:600;margin-top:20px;cursor:pointer;width:100%;}}
button:hover{{background:#b91c1c;}}
.error{{color:#dc2626;font-size:13px;margin-top:8px;}}
.footer{{color:#94a3b8;font-size:11px;margin-top:24px;text-align:center;}}
</style></head>
<body><div class="card">
<h1>❌ Reject Invoice</h1>
<p>Please provide a reason for rejecting invoice <strong>{invoice_number}</strong> from <strong>{vendor_name}</strong>.</p>
<form method="POST" action="/email-action/reject">
<input type="hidden" name="token" value="{token}">
<label for="reason">Rejection Reason *</label>
<textarea name="reason" id="reason" placeholder="Enter the reason for rejection..." required></textarea>
{error_html}
<button type="submit">✕ Submit Rejection</button>
</form>
<div class="footer">InvoiceFlow Invoice Approval System</div>
</div></body></html>"""


def generate_action_token(invoice_id: int, action: str, db: Session,
                          approver_email: str = None) -> str:
    """Generate a signed single-use JWT for email approval/rejection."""
    jti = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=24)
    payload = {
        "sub": invoice_id,
        "action": action,
        "jti": jti,
        "iat": now,
        "exp": expires,
    }
    if approver_email:
        payload["approver_email"] = approver_email
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    # Store token in DB for replay protection
    db_token = EmailActionTokenDB(
        jti=jti,
        invoice_id=invoice_id,
        approver_email=approver_email,
        action=action,
        created_at=now,
        expires_at=expires,
    )
    db.add(db_token)
    db.commit()
    return token


def verify_action_token(token: str, expected_action: str, db: Session) -> tuple:
    """Verify token. Returns (invoice_id, status) where status is 'valid', 'expired', 'used', or 'invalid'."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        invoice_id = payload.get("sub")
        action = payload.get("action")
        jti = payload.get("jti")
        if not invoice_id or action != expected_action or not jti:
            return None, "invalid"
        # Check token in DB
        db_token = db.query(EmailActionTokenDB).filter(EmailActionTokenDB.jti == jti).first()
        if not db_token:
            return None, "invalid"
        if db_token.used:
            return None, "used"
        # Check expiry
        now = datetime.now(timezone.utc)
        if db_token.expires_at and db_token.expires_at < now:
            return None, "expired"
        return invoice_id, "valid"
    except JWTError:
        return None, "invalid"


def mark_token_used(jti: str, ip: str, user_agent: str, db: Session):
    db_token = db.query(EmailActionTokenDB).filter(EmailActionTokenDB.jti == jti).first()
    if db_token:
        db_token.used = True
        db_token.used_at = datetime.now(timezone.utc)
        db_token.used_by_ip = ip
        db_token.used_by_user_agent = user_agent
        db.commit()


def _make_detail_table(inv) -> str:
    gross = inv.amount + (inv.gst_tax_amount or 0)
    net = gross - (inv.tds_amount or 0)
    return f"""
    <div class="detail">
      <strong>Invoice:</strong> {inv.invoice_number}<br>
      <strong>Vendor:</strong> {inv.vendor_name}<br>
      <strong>Amount:</strong> ₹{inv.amount:,.2f}<br>
      <strong>GST ({inv.gst_tax_percent}%):</strong> ₹{inv.gst_tax_amount:,.2f}<br>
      <strong>Gross:</strong> ₹{gross:,.2f}<br>
      <strong>TDS ({inv.tds_percent}%):</strong> ₹{inv.tds_amount:,.2f}<br>
      <strong>Net Payable:</strong> ₹{net:,.2f}
    </div>"""


@router.get("/approve", response_class=HTMLResponse)
def email_approve(token: str = Query(...), request: Request = None,
                  db: Session = Depends(get_db)):
    ip = request.client.host if request else "unknown"
    ua = request.headers.get("user-agent", "unknown") if request else "unknown"

    invoice_id, status = verify_action_token(token, "approve", db)

    if status == "expired":
        return CONFIRMATION_HTML.format(
            title="This approval link has expired.",
            icon="⏰",
            body="<p>The approval link has expired. Tokens are valid for 24 hours.</p>"
                 "<p>Please contact the uploader to send a new approval request.</p>"
        )

    if status == "used":
        return CONFIRMATION_HTML.format(
            title="This approval link has already been used.",
            icon="🔁",
            body="<p>This invoice has already been processed using this link.</p>"
                 "<p>Each link can only be used once. Contact the uploader if you need to take further action.</p>"
        )

    if not invoice_id:
        return CONFIRMATION_HTML.format(
            title="Invalid or Expired Link",
            icon="⚠️",
            body="<p>This approval link is invalid, expired, or has already been used.</p>"
                 "<p>Please contact the uploader to send a new request.</p>"
        )

    inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first()
    if not inv:
        return CONFIRMATION_HTML.format(
            title="Invoice Not Found",
            icon="❓",
            body="<p>The invoice referenced in this link no longer exists.</p>"
        )

    if inv.status != InvoiceStatus.PENDING_APPROVAL:
        return CONFIRMATION_HTML.format(
            title="Invoice Already Processed",
            icon="ℹ️",
            body=f"<p>This invoice has already been <strong>{inv.status.value}</strong> and cannot be approved again.</p>"
                 + _make_detail_table(inv)
        )

    # Find approver from token first, then fallback to invoice
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        jti = payload.get("jti")
        approver_email = payload.get("approver_email")
    except JWTError:
        jti = None
        approver_email = None

    approver = None
    if approver_email:
        approver = db.query(UserDB).filter(UserDB.email == approver_email).first()
    if not approver:
        # Fallback to selected approvers from invoice
        for ae in [inv.selected_approver_email, inv.selected_approver2_email, inv.selected_approver3_email]:
            if ae:
                approver = db.query(UserDB).filter(UserDB.email == ae).first()
                if approver:
                    break
    if not approver:
        approver = db.query(UserDB).filter(
            UserDB.role == UserRole.APPROVER, UserDB.is_active == True
        ).first()

    # Mark token used
    if jti:
        mark_token_used(jti, ip, ua, db)

    inv.status = InvoiceStatus.APPROVED
    inv.approved_by_id = approver.id if approver else None
    inv.approved_at = datetime.now(timezone.utc)
    db.flush()

    # Audit log with IP and browser
    workflows._log(db, inv, approver, "Approve (Email)",
                   f"Via email link | IP: {ip} | Browser: {ua[:60]} | Method: Email Link")

    inv.status = InvoiceStatus.SENT_TO_ACCOUNTANT
    workflows._log(db, inv, approver, "Forward to Accountant (Email)", "Status -> Sent to Accountant")
    db.commit()
    db.refresh(inv)

    # Notify accountant
    uploader = db.query(UserDB).filter(UserDB.id == inv.uploaded_by_id).first()
    accountant_email = emails.get_accountant_email()
    download_link = f"{settings.BACKEND_BASE_URL}/invoices/{inv.id}/attachment"
    ok, info = emails.send_email(
        db, approver, accountant_email,
        f"[Approved] Invoice {inv.invoice_number} — Payment Required — ₹{inv.amount:,.2f}",
        emails.template_to_accountant(inv, download_link, "Approved via email link"),
    )
    workflows._log(db, inv, approver, "Email Sent to Accountant",
                   f"To: {accountant_email} | {'OK' if ok else 'FAILED'} {info}",
                   email_to=accountant_email)

    if uploader:
        emails.send_email(
            db, approver, uploader.email,
            f"Your invoice {inv.invoice_number} was approved",
            f"<p>Good news! Your invoice <strong>{inv.invoice_number}</strong> for "
            f"<strong>₹{inv.amount:,.2f}</strong> from <strong>{inv.vendor_name}</strong> has been approved.</p>"
            f"<p>It has been forwarded to the accountant for payment processing.</p>",
        )
        workflows._log(db, inv, approver, "Email Sent to Uploader (Approval)",
                       f"To: {uploader.email}", email_to=uploader.email)

    return CONFIRMATION_HTML.format(
        title="Invoice Approved Successfully!",
        icon="✅",
        body=f"<p>Invoice <strong>{inv.invoice_number}</strong> has been approved and forwarded to the accountant for payment processing.</p>"
             + _make_detail_table(inv)
    )


@router.get("/reject", response_class=HTMLResponse)
def email_reject_form(token: str = Query(...), request: Request = None,
                      db: Session = Depends(get_db)):
    invoice_id, status = verify_action_token(token, "reject", db)

    if status == "expired":
        return CONFIRMATION_HTML.format(
            title="This rejection link has expired.",
            icon="⏰",
            body="<p>The rejection link has expired. Tokens are valid for 24 hours.</p>"
                 "<p>Please contact the uploader to send a new request.</p>"
        )

    if status == "used":
        return CONFIRMATION_HTML.format(
            title="This rejection link has already been used.",
            icon="🔁",
            body="<p>This invoice has already been processed using this link.</p>"
                 "<p>Each link can only be used once.</p>"
        )

    if not invoice_id:
        return CONFIRMATION_HTML.format(
            title="Invalid or Expired Link",
            icon="⚠️",
            body="<p>This rejection link is invalid, expired, or has already been used.</p>"
                 "<p>Please contact the uploader to send a new request.</p>"
        )

    inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first()
    if not inv:
        return CONFIRMATION_HTML.format(
            title="Invoice Not Found",
            icon="❓",
            body="<p>The invoice referenced in this link no longer exists.</p>"
        )

    if inv.status != InvoiceStatus.PENDING_APPROVAL:
        return CONFIRMATION_HTML.format(
            title="Invoice Already Processed",
            icon="ℹ️",
            body=f"<p>This invoice has already been <strong>{inv.status.value}</strong> and cannot be rejected.</p>"
                 + _make_detail_table(inv)
        )

    return REJECT_FORM_HTML.format(
        token=token,
        invoice_number=inv.invoice_number,
        vendor_name=inv.vendor_name,
        error_html="",
    )


@router.post("/reject", response_class=HTMLResponse)
async def email_reject_submit(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    token = form.get("token", "")
    reason = form.get("reason", "").strip()
    ip = request.client.host if request else "unknown"
    ua = request.headers.get("user-agent", "unknown")

    if not reason:
        invoice_id, status = verify_action_token(token, "reject", db) if token else (None, "invalid")
        inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first() if invoice_id else None
        return REJECT_FORM_HTML.format(
            token=token,
            invoice_number=inv.invoice_number if inv else "",
            vendor_name=inv.vendor_name if inv else "",
            error_html='<div class="error">Rejection reason is required.</div>',
        )

    invoice_id, status = verify_action_token(token, "reject", db) if token else (None, "invalid")
    if status == "expired":
        return CONFIRMATION_HTML.format(title="This rejection link has expired.", icon="⏰",
            body="<p>This rejection link has expired. Tokens are valid for 24 hours.</p>"
                 "<p>Please contact the uploader to send a new request.</p>")
    if status == "used":
        return CONFIRMATION_HTML.format(title="This rejection link has already been used.", icon="🔁",
            body="<p>This invoice has already been processed using this link.</p>"
                 "<p>Each link can only be used once.</p>")
    if not invoice_id:
        return CONFIRMATION_HTML.format(title="Invalid or Expired Link", icon="⚠️",
            body="<p>This rejection link is invalid, expired, or has already been used.</p>")

    inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first()
    if not inv:
        return CONFIRMATION_HTML.format(title="Invoice Not Found", icon="❓",
                                        body="<p>The invoice no longer exists.</p>")

    if inv.status != InvoiceStatus.PENDING_APPROVAL:
        return CONFIRMATION_HTML.format(
            title="Invoice Already Processed", icon="ℹ️",
            body=f"<p>This invoice has already been <strong>{inv.status.value}</strong>.</p>"
        )

    # Mark token used and find approver from token
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        jti = payload.get("jti")
        approver_email = payload.get("approver_email")
    except JWTError:
        jti = None
        approver_email = None

    approver = None
    if approver_email:
        approver = db.query(UserDB).filter(UserDB.email == approver_email).first()
    if not approver:
        for ae in [inv.selected_approver_email, inv.selected_approver2_email, inv.selected_approver3_email]:
            if ae:
                approver = db.query(UserDB).filter(UserDB.email == ae).first()
                if approver:
                    break
    if not approver:
        approver = db.query(UserDB).filter(
            UserDB.role == UserRole.APPROVER, UserDB.is_active == True
        ).first()

    if jti:
        mark_token_used(jti, ip, ua, db)

    inv.status = InvoiceStatus.REJECTED
    inv.rejection_reason = reason
    inv.approved_by_id = approver.id if approver else None
    inv.approval_comments = reason
    workflows._log(db, inv, approver, "Reject (Email)",
                   f"Via email link | Reason: {reason} | IP: {ip} | Browser: {ua[:60]} | Method: Email Link")
    db.commit()
    db.refresh(inv)

    # Notify uploader
    uploader = db.query(UserDB).filter(UserDB.id == inv.uploaded_by_id).first()
    if uploader:
        ok, info = emails.send_email(
            db, approver, uploader.email,
            f"[Rejected] Your invoice {inv.invoice_number} was returned",
            emails.template_rejected_to_uploader(inv, reason),
        )
        workflows._log(db, inv, approver, "Email Sent to Uploader (Rejection)",
                       f"To: {uploader.email} | {'OK' if ok else 'FAILED'} {info}",
                       email_to=uploader.email)

    return CONFIRMATION_HTML.format(
        title="Invoice Rejected",
        icon="ℹ️",
        body=f"<p>Invoice <strong>{inv.invoice_number}</strong> from <strong>{inv.vendor_name}</strong> has been rejected.</p>"
             f"<p>Reason: {reason}</p>"
             + _make_detail_table(inv)
    )
