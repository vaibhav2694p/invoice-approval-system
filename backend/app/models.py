from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, nullable=False)  # uploader, director, accountant
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    invoices = relationship("Invoice", back_populates="uploader")
    approvals = relationship("Approval", back_populates="director")
    payments = relationship("Payment", back_populates="accountant")

class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    voucher_number = Column(String, unique=True, index=True, nullable=False)
    vendor_name = Column(String, nullable=False)
    invoice_number = Column(String, unique=True, index=True, nullable=False)
    invoice_date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    invoice_amount = Column(Float, nullable=False)
    gst_tax = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)
    status = Column(String, default="uploaded")  # uploaded, pending_approval, approved, rejected, sent_to_accountant, paid
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    uploader = relationship("User", back_populates="invoices")
    attachments = relationship("Attachment", back_populates="invoice")
    approvals = relationship("Approval", back_populates="invoice")
    payments = relationship("Payment", back_populates="invoice")
    audit_logs = relationship("AuditLog", back_populates="invoice")

class Attachment(Base):
    __tablename__ = "attachments"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="attachments")

class Approval(Base):
    __tablename__ = "approvals"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    director_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String, nullable=False)  # approved, rejected
    comments = Column(Text, nullable=True)
    approved_at = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="approvals")
    director = relationship("User", back_populates="approvals")

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    accountant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    payment_date = Column(DateTime, nullable=False)
    payment_mode = Column(String, nullable=False)  # bank_transfer, credit_card, cash, etc.
    transaction_number = Column(String, nullable=True)
    paid_amount = Column(Float, nullable=False)
    remaining_balance = Column(Float, nullable=False)
    payment_proof_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="payments")
    accountant = relationship("User", back_populates="payments")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    action = Column(String, nullable=False)  # upload, approve, reject, send_to_accountant, pay, etc.
    performed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="audit_logs")
    performer = relationship("User", back_populates="audit_logs")