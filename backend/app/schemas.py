from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    UPLOADER = "uploader"
    DIRECTOR = "director"
    ACCOUNTANT = "accountant"

class InvoiceStatus(str, Enum):
    UPLOADED = "uploaded"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    SENT_TO_ACCOUNTANT = "sent_to_accountant"
    PAID = "paid"

class PaymentMode(str, Enum):
    BANK_TRANSFER = "bank_transfer"
    CREDIT_CARD = "credit_card"
    CASH = "cash"
    UPI = "upi"
    OTHER = "other"

class UserBase(BaseModel):
    username: str
    email: str
    full_name: str
    role: UserRole

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        orm_mode = True

class AttachmentBase(BaseModel):
    filename: str
    file_type: str

class Attachment(AttachmentBase):
    id: int
    file_path: str
    uploaded_at: datetime
    
    class Config:
        orm_mode = True

class ApprovalBase(BaseModel):
    status: str
    comments: Optional[str] = None

class ApprovalCreate(ApprovalBase):
    pass

class Approval(ApprovalBase):
    id: int
    invoice_id: int
    director_id: int
    approved_at: datetime
    
    class Config:
        orm_mode = True

class PaymentBase(BaseModel):
    payment_date: datetime
    payment_mode: PaymentMode
    transaction_number: Optional[str] = None
    paid_amount: float
    remaining_balance: float

class PaymentCreate(PaymentBase):
    pass

class Payment(PaymentBase):
    id: int
    invoice_id: int
    accountant_id: int
    created_at: datetime
    payment_proof_path: Optional[str] = None
    
    class Config:
        orm_mode = True

class InvoiceBase(BaseModel):
    vendor_name: str
    invoice_number: str
    invoice_date: datetime
    due_date: datetime
    invoice_amount: float
    gst_tax: float = 0.0
    notes: Optional[str] = None

class InvoiceCreate(InvoiceBase):
    pass

class Invoice(InvoiceBase):
    id: int
    voucher_number: str
    status: InvoiceStatus
    uploader_id: int
    created_at: datetime
    updated_at: datetime
    attachments: List[Attachment] = []
    approvals: List[Approval] = []
    payments: List[Payment] = []
    
    class Config:
        orm_mode = True

class InvoiceUpdate(BaseModel):
    vendor_name: Optional[str] = None
    invoice_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    invoice_amount: Optional[float] = None
    gst_tax: Optional[float] = None
    notes: Optional[str] = None
    status: Optional[InvoiceStatus] = None