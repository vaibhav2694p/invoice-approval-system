from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict, computed_field
from .models import UserRole, InvoiceStatus


class VendorCreate(BaseModel):
    vendor_name: str
    vendor_email: Optional[str] = None
    vendor_phone: Optional[str] = None
    vendor_address: Optional[str] = None
    bank_details: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None


class VendorUpdate(BaseModel):
    vendor_name: Optional[str] = None
    vendor_email: Optional[str] = None
    vendor_phone: Optional[str] = None
    vendor_address: Optional[str] = None
    bank_details: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    is_active: Optional[bool] = None


class VendorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    vendor_code: str
    vendor_name: str
    vendor_email: Optional[str]
    vendor_phone: Optional[str]
    vendor_address: Optional[str]
    bank_details: Optional[str]
    gst_number: Optional[str]
    pan_number: Optional[str]
    document_path: Optional[str]
    created_by_id: Optional[int]
    created_at: datetime
    is_active: bool
    created_by_name: Optional[str] = None

    @classmethod
    def from_vendor(cls, v, created_by=None):
        return cls(
            id=v.id, vendor_code=v.vendor_code, vendor_name=v.vendor_name,
            vendor_email=v.vendor_email, vendor_phone=v.vendor_phone,
            vendor_address=v.vendor_address, bank_details=v.bank_details,
            gst_number=v.gst_number, pan_number=v.pan_number,
            document_path=v.document_path, created_by_id=v.created_by_id,
            created_at=v.created_at, is_active=v.is_active,
            created_by_name=created_by.full_name if created_by else None,
        )


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    role: UserRole = UserRole.UPLOADER
    secondary_role: Optional[UserRole] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str]
    role: UserRole
    secondary_role: Optional[UserRole] = None
    is_active: bool
    gmail_connected: bool = False
    outlook_connected: bool = False

    class Config:
        from_attributes = True

    @classmethod
    def from_user(cls, u):
        return cls(
            id=u.id, email=u.email, full_name=u.full_name, role=u.role,
            secondary_role=u.secondary_role,
            is_active=u.is_active,
            gmail_connected=bool(u.gmail_access_token),
            outlook_connected=bool(u.outlook_access_token),
        )


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ApprovalAction(BaseModel):
    comment: Optional[str] = None


class PaymentAction(BaseModel):
    payment_date: datetime
    payment_mode: str
    transaction_number: str
    paid_amount: float
    remaining_balance: float
    accountant_comment: Optional[str] = None


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invoice_number: str
    voucher_number: str
    vendor_id: Optional[int] = None
    vendor_name: str
    vendor_email: Optional[str]
    invoice_date: datetime
    due_date: datetime
    amount: float
    gst_tax_percent: float
    gst_tax_amount: float
    tds_percent: float
    tds_amount: float
    notes: Optional[str]
    status: InvoiceStatus
    rejection_reason: Optional[str]
    approval_comments: Optional[str]
    approved_by_id: Optional[int]
    approved_at: Optional[datetime]
    payment_date: Optional[datetime]
    payment_mode: Optional[str]
    transaction_number: Optional[str]
    paid_amount: Optional[float]
    remaining_balance: Optional[float]
    accountant_comment: Optional[str]
    paid_by_id: Optional[int]
    uploaded_by_id: int
    created_at: datetime
    updated_at: datetime
    selected_approver_id: Optional[int] = None
    selected_approver_name: Optional[str] = None
    selected_approver_email: Optional[str] = None
    selected_approver2_id: Optional[int] = None
    selected_approver2_name: Optional[str] = None
    selected_approver2_email: Optional[str] = None
    selected_approver3_id: Optional[int] = None
    selected_approver3_name: Optional[str] = None
    selected_approver3_email: Optional[str] = None

    @computed_field
    @property
    def gross_amount(self) -> float:
        return round(self.amount + (self.gst_tax_amount or 0), 2)

    @computed_field
    @property
    def net_payable(self) -> float:
        return round(self.gross_amount - (self.tds_amount or 0), 2)


class AuditLogOut(BaseModel):
    id: int
    action: str
    details: Optional[str]
    timestamp: datetime
    performed_by_email: Optional[str] = None
    performed_by_name: Optional[str] = None

    @classmethod
    def from_log(cls, log):
        return cls(
            id=log.id, action=log.action, details=log.details,
            timestamp=log.timestamp,
            performed_by_email=log.performed_by_email or (log.performed_by.email if log.performed_by else None),
            performed_by_name=(log.performed_by.full_name if log.performed_by else None),
        )


class MonthlyReport(BaseModel):
    year: int
    month: int
    month_name: str
    total_invoices: int
    approved_invoices: int
    rejected_invoices: int
    paid_invoices: int
    pending_approval: int
    pending_payment: int
    total_amount: float
    total_gst: float
    total_tds: float
    total_paid: float
    vendor_summary: dict
    accountant_summary: dict


class FinancialYearReport(BaseModel):
    fy_label: str
    fy_start: int
    fy_end: int
    total_invoices: int
    approved_invoices: int
    rejected_invoices: int
    total_payments: int
    total_amount: float
    total_gst: float
    total_tds: float
    total_paid: float
    outstanding_payable: float
    vendor_totals: dict
    monthly_breakdown: dict
    payment_mode_breakdown: dict


class InvoiceUpdate(BaseModel):
    vendor_name: Optional[str] = None
    vendor_email: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    amount: Optional[float] = None
    gst_tax_percent: Optional[float] = None
    tds_percent: Optional[float] = None
    notes: Optional[str] = None


class SearchResult(BaseModel):
    invoices: List[InvoiceOut]
    total: int
    page: int
    per_page: int


class VendorWiseReport(BaseModel):
    vendor_name: str
    vendor_id: Optional[int] = None
    total_invoices: int
    total_amount: float
    total_gst: float
    total_tds: float
    total_paid: float
    pending_amount: float
    approved_invoices: int
    rejected_invoices: int
    pending_invoices: int


class VendorMonthlyReport(BaseModel):
    year: int
    month: int
    month_name: str
    vendors: List[VendorWiseReport]
    total_invoices: int
    total_amount: float
    total_gst: float
    total_tds: float
    total_paid: float


class InvoiceListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    invoices: List[InvoiceOut]
    total: int
    page: int
    page_size: int


class VendorListOut(BaseModel):
    vendors: List[VendorOut]
    total: int
    page: int
    page_size: int
