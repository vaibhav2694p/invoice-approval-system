from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean, Enum, Index
)
from sqlalchemy.orm import relationship
import enum
from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    UPLOADER = "uploader"
    APPROVER = "approver"
    ACCOUNTANT = "accountant"


class InvoiceStatus(str, enum.Enum):
    UPLOADED = "Uploaded"
    PENDING_APPROVAL = "Pending Approval"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    SENT_TO_ACCOUNTANT = "Sent to Accountant"
    PAYMENT_DONE = "Payment Done"


class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.UPLOADER, nullable=False)
    secondary_role = Column(Enum(UserRole), nullable=True)
    is_active = Column(Boolean, default=True)

    gmail_access_token = Column(Text, nullable=True)
    gmail_refresh_token = Column(Text, nullable=True)
    outlook_access_token = Column(Text, nullable=True)
    outlook_refresh_token = Column(Text, nullable=True)

    created_at = Column(DateTime, default=utcnow)


class InvoiceDB(Base):
    __tablename__ = "invoices"
    __table_args__ = (
        Index("ix_invoices_status", "status"),
        Index("ix_invoices_created_at", "created_at"),
        Index("ix_invoices_due_date", "due_date"),
        Index("ix_invoices_vendor_id", "vendor_id"),
        Index("ix_invoices_vendor_name", "vendor_name"),
        Index("ix_invoices_uploaded_by_id", "uploaded_by_id"),
        Index("ix_invoices_selected_approver", "selected_approver_id"),
        Index("ix_invoices_selected_approver2", "selected_approver2_id"),
        Index("ix_invoices_selected_approver3", "selected_approver3_id"),
    )
    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String, index=True, nullable=False)
    voucher_number = Column(String, unique=True, index=True, nullable=False)

    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    vendor_name = Column(String, nullable=False)
    vendor_email = Column(String, nullable=True)
    invoice_date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    amount = Column(Float, nullable=False)
    gst_tax_percent = Column(Float, default=0.0)
    gst_tax_amount = Column(Float, default=0.0)
    tds_percent = Column(Float, default=0.0)
    tds_amount = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)

    invoice_attachment_path = Column(String, nullable=True)
    payment_proof_path = Column(String, nullable=True)

    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.UPLOADED, nullable=False)

    rejection_reason = Column(Text, nullable=True)
    approval_comments = Column(Text, nullable=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)

    payment_date = Column(DateTime, nullable=True)
    payment_mode = Column(String, nullable=True)
    transaction_number = Column(String, nullable=True)
    paid_amount = Column(Float, nullable=True)
    remaining_balance = Column(Float, nullable=True)
    accountant_comment = Column(Text, nullable=True)
    paid_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    selected_approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    selected_approver_name = Column(String, nullable=True)
    selected_approver_email = Column(String, nullable=True)

    selected_approver2_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    selected_approver2_name = Column(String, nullable=True)
    selected_approver2_email = Column(String, nullable=True)

    selected_approver3_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    selected_approver3_name = Column(String, nullable=True)
    selected_approver3_email = Column(String, nullable=True)

    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    uploader = relationship("UserDB", foreign_keys=[uploaded_by_id])
    approved_by = relationship("UserDB", foreign_keys=[approved_by_id])
    selected_approver = relationship("UserDB", foreign_keys=[selected_approver_id])
    selected_approver2 = relationship("UserDB", foreign_keys=[selected_approver2_id])
    selected_approver3 = relationship("UserDB", foreign_keys=[selected_approver3_id])
    paid_by = relationship("UserDB", foreign_keys=[paid_by_id])
    vendor = relationship("VendorDB", back_populates="invoices")
    audit_logs = relationship("AuditLogDB", back_populates="invoice",
                              cascade="all, delete-orphan", order_by="AuditLogDB.timestamp.asc()")


class VendorDB(Base):
    __tablename__ = "vendors"
    id = Column(Integer, primary_key=True, index=True)
    vendor_code = Column(String, unique=True, index=True, nullable=False)
    vendor_name = Column(String, nullable=False)
    vendor_email = Column(String, nullable=True)
    vendor_phone = Column(String, nullable=True)
    vendor_address = Column(Text, nullable=True)
    bank_details = Column(Text, nullable=True)
    gst_number = Column(String, nullable=True)
    pan_number = Column(String, nullable=True)
    document_path = Column(String, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    is_active = Column(Boolean, default=True)

    created_by = relationship("UserDB", foreign_keys=[created_by_id])
    invoices = relationship("InvoiceDB", back_populates="vendor")


class AuditLogDB(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False)
    action = Column(String, nullable=False)
    performed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    performed_by_email = Column(String, nullable=True)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=utcnow, nullable=False)

    invoice = relationship("InvoiceDB", back_populates="audit_logs")
    performed_by = relationship("UserDB")


class EmailActionTokenDB(Base):
    __tablename__ = "email_action_tokens"
    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String, unique=True, index=True, nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    approver_email = Column(String, nullable=True)
    action = Column(String, nullable=False)  # "approve" or "reject"
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    used_by_ip = Column(String, nullable=True)
    used_by_user_agent = Column(String, nullable=True)
