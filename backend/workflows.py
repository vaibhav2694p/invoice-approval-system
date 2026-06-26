"""Invoice workflow transitions and audit logging."""
import os
import secrets
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from .models import InvoiceDB, AuditLogDB, InvoiceStatus, UserDB, UserRole
from .emails import (
    send_email, template_to_approvers, template_to_accountant,
    template_rejected_to_uploader, template_payment_done,
    get_accountant_email,
)
from .pdf_generator import generate_voucher_pdf
from .config import settings, VOUCHER_DIR, UPLOAD_DIR
from .email_actions import generate_action_token


def _log(db: Session, invoice: InvoiceDB, user: Optional[UserDB],
         action: str, details: str = "", email_to: str = ""):
    log = AuditLogDB(
        invoice_id=invoice.id,
        action=action,
        performed_by_id=user.id if user else None,
        performed_by_email=email_to or (user.email if user else None),
        details=details,
    )
    db.add(log)
    db.commit()


def upload_invoice(db: Session, uploader: UserDB, data: dict,
                   attachment_path: Optional[str]) -> InvoiceDB:
    amount = data["amount"]
    gst_percent = data.get("gst_tax_percent", 0.0)
    tds_percent = data.get("tds_percent", 0.0)
    gst_amount = round(amount * gst_percent / 100.0, 2)
    tds_amount = round(amount * tds_percent / 100.0, 2)

    voucher = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"

    selected_approver_id = data.get("selected_approver_id")
    selected_approver_name = None
    selected_approver_email = None
    if selected_approver_id:
        approver_user = db.query(UserDB).filter(UserDB.id == selected_approver_id).first()
        if approver_user:
            selected_approver_name = approver_user.full_name
            selected_approver_email = approver_user.email

    selected_approver2_id = data.get("selected_approver2_id")
    selected_approver2_name = None
    selected_approver2_email = None
    if selected_approver2_id:
        approver2_user = db.query(UserDB).filter(UserDB.id == selected_approver2_id).first()
        if approver2_user:
            selected_approver2_name = approver2_user.full_name
            selected_approver2_email = approver2_user.email

    selected_approver3_id = data.get("selected_approver3_id")
    selected_approver3_name = None
    selected_approver3_email = None
    if selected_approver3_id:
        approver3_user = db.query(UserDB).filter(UserDB.id == selected_approver3_id).first()
        if approver3_user:
            selected_approver3_name = approver3_user.full_name
            selected_approver3_email = approver3_user.email

    inv = InvoiceDB(
        invoice_number=data["invoice_number"],
        voucher_number=voucher,
        vendor_id=data.get("vendor_id"),
        vendor_name=data["vendor_name"],
        vendor_email=data.get("vendor_email"),
        invoice_date=data["invoice_date"],
        due_date=data["due_date"],
        amount=amount,
        gst_tax_percent=gst_percent,
        gst_tax_amount=gst_amount,
        tds_percent=tds_percent,
        tds_amount=tds_amount,
        notes=data.get("notes"),
        invoice_attachment_path=attachment_path,
        uploaded_by_id=uploader.id,
        selected_approver_id=selected_approver_id,
        selected_approver_name=selected_approver_name,
        selected_approver_email=selected_approver_email,
        selected_approver2_id=selected_approver2_id,
        selected_approver2_name=selected_approver2_name,
        selected_approver2_email=selected_approver2_email,
        selected_approver3_id=selected_approver3_id,
        selected_approver3_name=selected_approver3_name,
        selected_approver3_email=selected_approver3_email,
        status=InvoiceStatus.UPLOADED,
    )
    db.add(inv)
    db.flush()
    _log(db, inv, uploader, "Upload", f"Invoice {inv.invoice_number} uploaded", uploader.email)

    inv.status = InvoiceStatus.PENDING_APPROVAL
    db.flush()
    _log(db, inv, uploader, "Submit for Approval", "Status -> Pending Approval")
    db.commit()
    db.refresh(inv)

    download_link = f"{settings.BACKEND_BASE_URL}/invoices/{inv.id}/attachment"

    uploader_name = uploader.full_name or uploader.email
    uploader_email = uploader.email

    # Send email to all selected approvers
    approver_emails = []
    if selected_approver_email:
        approver_emails.append(selected_approver_email)
    if selected_approver2_email and selected_approver2_email not in approver_emails:
        approver_emails.append(selected_approver2_email)
    if selected_approver3_email and selected_approver3_email not in approver_emails:
        approver_emails.append(selected_approver3_email)

    for email in approver_emails:
        # Generate per-approver tokens with their email embedded
        approve_url = f"{settings.BACKEND_BASE_URL}/email-action/approve?token={generate_action_token(inv.id, 'approve', db, approver_email=email)}"
        reject_url = f"{settings.BACKEND_BASE_URL}/email-action/reject?token={generate_action_token(inv.id, 'reject', db, approver_email=email)}"
        sender = db.query(UserDB).filter(UserDB.email == email).first() or uploader
        ok, info = send_email(
            db, sender, email,
            f"[Action Required] Invoice {inv.invoice_number} — {inv.vendor_name} — ₹{inv.amount:,.2f}",
            template_to_approvers(inv, download_link, approve_url, reject_url,
                                  uploader_name=uploader_name, uploader_email=uploader_email),
            attachments=[attachment_path] if attachment_path and os.path.exists(attachment_path) else None,
        )
        _log(db, inv, sender, "Email Sent to Approver",
             f"To: {email} | {'OK' if ok else 'FAILED'} {info}",
             email_to=email)
    return inv


def approver_approve(db: Session, approver: UserDB, invoice_id: int, comments: Optional[str]) -> InvoiceDB:
    inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    if inv.status != InvoiceStatus.PENDING_APPROVAL:
        raise HTTPException(400, f"Cannot approve from status {inv.status.value}")

    inv.status = InvoiceStatus.APPROVED
    inv.approved_by_id = approver.id
    inv.approved_at = datetime.now(timezone.utc)
    inv.approval_comments = comments
    _log(db, inv, approver, "Approve", f"Comments: {comments or ''}")

    inv.status = InvoiceStatus.SENT_TO_ACCOUNTANT
    _log(db, inv, approver, "Forward to Accountant", "Status -> Sent to Accountant")
    db.commit()
    db.refresh(inv)

    uploader = db.query(UserDB).filter(UserDB.id == inv.uploaded_by_id).first()
    accountant_email = get_accountant_email()
    download_link = f"{settings.BACKEND_BASE_URL}/invoices/{inv.id}/attachment"
    ok, info = send_email(
        db, approver, accountant_email,
        f"[Approved] Invoice {inv.invoice_number} — Payment Required — ₹{inv.amount:,.2f}",
        template_to_accountant(inv, download_link, comments or ""),
        attachments=[inv.invoice_attachment_path] if inv.invoice_attachment_path and os.path.exists(inv.invoice_attachment_path) else None,
    )
    _log(db, inv, approver, "Email Sent to Accountant",
         f"To: {accountant_email} | {'OK' if ok else 'FAILED'} {info}",
         email_to=accountant_email)

    if uploader:
        send_email(
            db, approver, uploader.email,
            f"Your invoice {inv.invoice_number} was approved",
            f"<p>Good news! Your invoice <strong>{inv.invoice_number}</strong> for "
            f"<strong>₹{inv.amount:,.2f}</strong> from <strong>{inv.vendor_name}</strong> has been approved.</p>"
            f"<p>It has been forwarded to the accountant for payment processing.</p>",
        )
        _log(db, inv, approver, "Email Sent to Uploader (Approval)",
             f"To: {uploader.email}", email_to=uploader.email)
    return inv


def approver_reject(db: Session, approver: UserDB, invoice_id: int, reason: str) -> InvoiceDB:
    inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    if inv.status != InvoiceStatus.PENDING_APPROVAL:
        raise HTTPException(400, f"Cannot reject from status {inv.status.value}")
    if not reason or not reason.strip():
        raise HTTPException(400, "Rejection reason is required")

    inv.status = InvoiceStatus.REJECTED
    inv.rejection_reason = reason
    inv.approved_by_id = approver.id
    inv.approval_comments = reason
    _log(db, inv, approver, "Reject", f"Reason: {reason}")
    db.commit()
    db.refresh(inv)

    uploader = db.query(UserDB).filter(UserDB.id == inv.uploaded_by_id).first()
    if uploader:
        ok, info = send_email(
            db, approver, uploader.email,
            f"[Rejected] Your invoice {inv.invoice_number} was returned",
            template_rejected_to_uploader(inv, reason),
        )
        _log(db, inv, approver, "Email Sent to Uploader (Rejection)",
             f"To: {uploader.email} | {'OK' if ok else 'FAILED'} {info}",
             email_to=uploader.email)
    return inv


def accountant_process_payment(db: Session, accountant: UserDB, invoice_id: int,
                                payment_data: dict, proof_path: Optional[str]) -> InvoiceDB:
    inv = db.query(InvoiceDB).filter(InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    if inv.status != InvoiceStatus.SENT_TO_ACCOUNTANT:
        raise HTTPException(400, f"Cannot process payment from status {inv.status.value}")

    inv.payment_date = payment_data["payment_date"]
    inv.payment_mode = payment_data["payment_mode"]
    inv.transaction_number = payment_data["transaction_number"]
    inv.paid_amount = payment_data["paid_amount"]
    inv.remaining_balance = payment_data["remaining_balance"]
    inv.accountant_comment = payment_data.get("accountant_comment")
    inv.payment_proof_path = proof_path
    inv.paid_by_id = accountant.id

    inv.status = InvoiceStatus.PAYMENT_DONE

    details = (f"Mode: {inv.payment_mode}, Txn: {inv.transaction_number}, "
               f"Paid: ₹{inv.paid_amount:,.2f}, Balance: ₹{inv.remaining_balance:,.2f}")
    _log(db, inv, accountant, "Process Payment", details)
    db.commit()
    db.refresh(inv)

    uploader = db.query(UserDB).filter(UserDB.id == inv.uploaded_by_id).first()
    approver = db.query(UserDB).filter(UserDB.id == inv.approved_by_id).first()
    pdf_path = generate_voucher_pdf(inv, uploader, approver, accountant, VOUCHER_DIR)
    _log(db, inv, accountant, "Generate Voucher", f"PDF: {os.path.basename(pdf_path)}")

    voucher_link = f"{settings.BACKEND_BASE_URL}/invoices/{inv.id}/voucher"
    recipients = []
    if uploader:
        recipients.append(uploader.email)
    if approver:
        recipients.append(approver.email)
    for recip in set(recipients):
        send_email(db, accountant, recip,
                   f"Payment processed for invoice {inv.invoice_number}",
                   template_payment_done(inv, accountant.email, voucher_link),
                   attachments=[pdf_path])
        _log(db, inv, accountant, "Email Sent (Payment Done)",
             f"PDF attached", email_to=recip)
    return inv


def get_invoice_history(db: Session, invoice_id: int):
    return db.query(AuditLogDB).filter(AuditLogDB.invoice_id == invoice_id).order_by(AuditLogDB.timestamp.asc()).all()
