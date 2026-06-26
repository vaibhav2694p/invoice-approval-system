"""FastAPI entry point for the InvoiceFlow Invoice Approval System."""
import os
import io
import secrets
import calendar
import zipfile
import logging
from datetime import datetime, date, timezone
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, extract

from .database import Base, engine, get_db


class UvicornNoiseFilter(logging.Filter):
    def filter(self, record):
        return "Invalid HTTP request received" not in record.getMessage()

logging.getLogger("uvicorn.error").addFilter(UvicornNoiseFilter())
from . import models, schemas, workflows, emails
from .email_actions import router as email_actions_router
from .oauth_handlers import get_gmail_auth_url, exchange_gmail_code, get_outlook_auth_url, exchange_outlook_code
from .auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_roles, has_role,
)
from .config import settings, UPLOAD_DIR, VOUCHER_DIR

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    # Configure for production: restrict to your actual frontend domain
    allow_origins=["http://localhost:8501", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(email_actions_router)


@app.on_event("startup")
def seed_data():
    db = next(get_db())

    COMMON_PASSWORD = os.getenv("SEED_PASSWORD", "ChangeMe@2024")
    hashed = hash_password(COMMON_PASSWORD)

    users_to_seed = [
        ("admin@example.com", "Vaibhav", models.UserRole.ADMIN, "Admin"),
        ("uploader@example.com", "Demo Uploader", models.UserRole.UPLOADER, "Uploader"),
        ("approver1@example.com", "Demo Approver 1", models.UserRole.APPROVER, "Approver"),
        ("approver2@example.com", "Demo Approver 2", models.UserRole.APPROVER, "Approver"),
        ("approver3@example.com", "Demo Approver 3", models.UserRole.APPROVER, "Approver"),
        ("accountant@example.com", "Demo Accountant", models.UserRole.ACCOUNTANT, "Accountant"),
    ]

    for email, name, role, label in users_to_seed:
        existing = db.query(models.UserDB).filter(models.UserDB.email == email).first()
        if not existing:
            db.add(models.UserDB(email=email, full_name=name,
                                 hashed_password=hashed, role=role))
        else:
            existing.hashed_password = hashed
    # Set Sunil as dual role: ACCOUNTANT + UPLOADER
    sunil = db.query(models.UserDB).filter(models.UserDB.email == "accountant@example.com").first()
    if sunil and not sunil.secondary_role:
        sunil.secondary_role = models.UserRole.UPLOADER
    db.commit()


@app.get("/")
def root():
    return {"app": settings.APP_NAME, "company": settings.COMPANY_NAME, "status": "running"}


@app.post("/auth/register", response_model=schemas.UserOut)
def register(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.UserDB).filter(models.UserDB.email == payload.email).first():
        raise HTTPException(400, "Email already registered")
    u = models.UserDB(
        email=payload.email, full_name=payload.full_name,
        hashed_password=hash_password(payload.password), role=payload.role,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return schemas.UserOut.from_user(u)


@app.post("/auth/login", response_model=schemas.Token)
def login(form: schemas.UserLogin, db: Session = Depends(get_db)):
    u = db.query(models.UserDB).filter(models.UserDB.email == form.email).first()
    if not u or not verify_password(form.password, u.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    expires = 7 * 24 * 60 if form.remember_me else None  # 7 days or default (ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token({"sub": str(u.id)}, expires_minutes=expires)
    return schemas.Token(access_token=token, user=schemas.UserOut.from_user(u))


@app.get("/auth/me", response_model=schemas.UserOut)
def me(user: models.UserDB = Depends(get_current_user)):
    return schemas.UserOut.from_user(user)


# ============ OAuth ============
# In-memory store: state -> user_id
_oauth_states: dict = {}


@app.get("/auth/gmail/url")
def gmail_auth_url(user: models.UserDB = Depends(get_current_user)):
    state = secrets.token_urlsafe(16)
    _oauth_states[state] = user.id
    url = get_gmail_auth_url(state)
    if not url:
        raise HTTPException(400, "Gmail OAuth not configured (set GMAIL_CLIENT_ID)")
    return {"url": url, "state": state}


@app.get("/auth/gmail/callback")
def gmail_callback(code: str, state: str = None, db: Session = Depends(get_db)):
    user_id = _oauth_states.pop(state, None)
    if not user_id:
        raise HTTPException(400, "Invalid or expired state")
    token_data = exchange_gmail_code(code)
    if not token_data:
        raise HTTPException(400, "Failed to exchange Gmail code")
    u = db.query(models.UserDB).filter(models.UserDB.id == user_id).first()
    if u:
        u.gmail_access_token = token_data.get("access_token")
        u.gmail_refresh_token = token_data.get("refresh_token")
        db.commit()
    return RedirectResponse(url=f"{settings.FRONTEND_BASE_URL}?oauth=gmail_connected")


@app.get("/auth/outlook/url")
def outlook_auth_url(user: models.UserDB = Depends(get_current_user)):
    state = secrets.token_urlsafe(16)
    _oauth_states[state] = user.id
    url = get_outlook_auth_url(state)
    if not url:
        raise HTTPException(400, "Outlook OAuth not configured (set OUTLOOK_CLIENT_ID)")
    return {"url": url, "state": state}


@app.get("/auth/outlook/callback")
def outlook_callback(code: str, state: str = None, db: Session = Depends(get_db)):
    user_id = _oauth_states.pop(state, None)
    if not user_id:
        return RedirectResponse(url=f"{settings.FRONTEND_BASE_URL}?oauth=outlook_error")
    token_data = exchange_outlook_code(code)
    if not token_data:
        return RedirectResponse(url=f"{settings.FRONTEND_BASE_URL}?oauth=outlook_error")
    u = db.query(models.UserDB).filter(models.UserDB.id == user_id).first()
    if u:
        u.outlook_access_token = token_data.get("access_token")
        u.outlook_refresh_token = token_data.get("refresh_token")
        db.commit()
    return RedirectResponse(url=f"{settings.FRONTEND_BASE_URL}?oauth=outlook_connected")


# ============ Vendor Master (Admin Only) ============
@app.get("/vendors", response_model=schemas.VendorListOut)
def list_vendors(
    active_only: bool = Query(False),
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(models.VendorDB)
    if active_only:
        q = q.filter(models.VendorDB.is_active == True)
    if search:
        pattern = f"%{search}%"
        q = q.filter(
            (models.VendorDB.vendor_name.ilike(pattern)) |
            (models.VendorDB.vendor_email.ilike(pattern)) |
            (models.VendorDB.vendor_code.ilike(pattern))
        )
    total = q.count()
    vendors = q.order_by(models.VendorDB.vendor_name.asc()).offset((page - 1) * page_size).limit(page_size).all()
    result = []
    for v in vendors:
        creator = db.query(models.UserDB).filter(models.UserDB.id == v.created_by_id).first() if v.created_by_id else None
        result.append(schemas.VendorOut.from_vendor(v, creator))
    return schemas.VendorListOut(vendors=result, total=total, page=page, page_size=page_size)


@app.get("/vendors/{vendor_id}", response_model=schemas.VendorOut)
def get_vendor(vendor_id: int, user: models.UserDB = Depends(get_current_user),
               db: Session = Depends(get_db)):
    v = db.query(models.VendorDB).filter(models.VendorDB.id == vendor_id).first()
    if not v:
        raise HTTPException(404, "Vendor not found")
    creator = db.query(models.UserDB).filter(models.UserDB.id == v.created_by_id).first() if v.created_by_id else None
    return schemas.VendorOut.from_vendor(v, creator)


@app.post("/vendors", response_model=schemas.VendorOut)
def create_vendor(
    payload: schemas.VendorCreate,
    user: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    existing = db.query(models.VendorDB).filter(
        models.VendorDB.vendor_name.ilike(payload.vendor_name)
    ).first()
    if existing:
        raise HTTPException(400, "Vendor with this name already exists")
    vendor_code = f"VND-{secrets.token_hex(3).upper()}"
    v = models.VendorDB(
        vendor_code=vendor_code,
        vendor_name=payload.vendor_name,
        vendor_email=payload.vendor_email,
        vendor_phone=payload.vendor_phone,
        vendor_address=payload.vendor_address,
        bank_details=payload.bank_details,
        gst_number=payload.gst_number,
        pan_number=payload.pan_number,
        created_by_id=user.id,
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return schemas.VendorOut.from_vendor(v, user)


@app.put("/vendors/{vendor_id}", response_model=schemas.VendorOut)
def update_vendor(
    vendor_id: int,
    payload: schemas.VendorUpdate,
    user: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    v = db.query(models.VendorDB).filter(models.VendorDB.id == vendor_id).first()
    if not v:
        raise HTTPException(404, "Vendor not found")
    update_data = payload.model_dump(exclude_unset=True)
    for k, val in update_data.items():
        setattr(v, k, val)
    db.commit()
    db.refresh(v)
    creator = db.query(models.UserDB).filter(models.UserDB.id == v.created_by_id).first() if v.created_by_id else None
    return schemas.VendorOut.from_vendor(v, creator)


@app.delete("/vendors/{vendor_id}")
def delete_vendor(
    vendor_id: int,
    user: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    v = db.query(models.VendorDB).filter(models.VendorDB.id == vendor_id).first()
    if not v:
        raise HTTPException(404, "Vendor not found")
    v.is_active = False
    db.commit()
    return {"ok": True, "message": f"Vendor {v.vendor_name} deactivated"}


@app.post("/vendors/{vendor_id}/upload-document")
def upload_vendor_document(
    vendor_id: int,
    document: UploadFile = File(...),
    user: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    v = db.query(models.VendorDB).filter(models.VendorDB.id == vendor_id).first()
    if not v:
        raise HTTPException(404, "Vendor not found")
    vendor_dir = os.path.join(UPLOAD_DIR, "vendors", v.vendor_code)
    os.makedirs(vendor_dir, exist_ok=True)
    safe_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{document.filename}"
    doc_path = os.path.join(vendor_dir, safe_name)
    with open(doc_path, "wb") as f:
        f.write(document.file.read())
    v.document_path = doc_path
    db.commit()
    return {"ok": True, "message": "Document uploaded", "path": doc_path}


@app.get("/vendors/{vendor_id}/document")
def download_vendor_document(
    vendor_id: int,
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    v = db.query(models.VendorDB).filter(models.VendorDB.id == vendor_id).first()
    if not v or not v.document_path:
        raise HTTPException(404, "No document found")
    if not os.path.exists(v.document_path):
        raise HTTPException(404, "Document file not found")
    return FileResponse(v.document_path, filename=os.path.basename(v.document_path))


def _gross(inv): return round(inv.amount + (inv.gst_tax_amount or 0), 2)
def _net(inv): return round(_gross(inv) - (inv.tds_amount or 0), 2)


# ============ Vendor-Wise Reports ============
@app.get("/reports/vendor-wise")
def vendor_wise_report(
    year: int = Query(..., ge=2020, le=2050),
    month: int = Query(..., ge=1, le=12),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    invs = db.query(models.InvoiceDB).filter(
        extract("year", models.InvoiceDB.invoice_date) == year,
        extract("month", models.InvoiceDB.invoice_date) == month,
    ).all()
    month_name = calendar.month_name[month]

    vendor_data = {}
    for inv in invs:
        vname = inv.vendor_name
        if vname not in vendor_data:
            vendor_data[vname] = {
                "vendor_name": vname, "vendor_id": inv.vendor_id,
                "total_invoices": 0, "total_amount": 0, "total_gst": 0,
                "total_tds": 0, "total_paid": 0, "pending_amount": 0,
                "total_gross_amount": 0, "total_net_payable": 0, "outstanding_amount": 0,
                "approved_invoices": 0, "rejected_invoices": 0, "pending_invoices": 0,
            }
        vd = vendor_data[vname]
        vd["total_invoices"] += 1
        vd["total_amount"] += inv.amount
        vd["total_gst"] += inv.gst_tax_amount or 0
        vd["total_tds"] += inv.tds_amount or 0
        vd["total_paid"] += inv.paid_amount or 0
        vd["total_gross_amount"] += _gross(inv)
        vd["total_net_payable"] += _net(inv)
        if inv.status == models.InvoiceStatus.APPROVED or inv.status == models.InvoiceStatus.SENT_TO_ACCOUNTANT:
            vd["approved_invoices"] += 1
        elif inv.status == models.InvoiceStatus.REJECTED:
            vd["rejected_invoices"] += 1
        elif inv.status in (models.InvoiceStatus.UPLOADED, models.InvoiceStatus.PENDING_APPROVAL):
            vd["pending_invoices"] += 1
    for vd in vendor_data.values():
        vd["pending_amount"] = round(vd["total_net_payable"] - vd["total_paid"], 2)
        vd["outstanding_amount"] = round(vd["total_net_payable"] - vd["total_paid"], 2)
        for k in ["total_amount", "total_gst", "total_tds", "total_paid", "total_gross_amount", "total_net_payable"]:
            vd[k] = round(vd[k], 2)

    vendors_list = sorted(vendor_data.values(), key=lambda x: x["total_amount"], reverse=True)
    return {
        "year": year, "month": month, "month_name": month_name,
        "vendors": vendors_list,
        "total_invoices": len(invs),
        "total_invoice_amount": round(sum(i.amount for i in invs), 2),
        "total_gst_amount": round(sum(i.gst_tax_amount or 0 for i in invs), 2),
        "total_gross_amount": round(sum(_gross(i) for i in invs), 2),
        "total_tds_amount": round(sum(i.tds_amount or 0 for i in invs), 2),
        "total_net_payable": round(sum(_net(i) for i in invs), 2),
        "total_paid": round(sum(i.paid_amount or 0 for i in invs), 2),
        "outstanding_amount": round(sum(_net(i) for i in invs) - sum(i.paid_amount or 0 for i in invs), 2),
    }


@app.get("/reports/vendor-wise-date")
def vendor_wise_date_report(
    date_from: str = Query(...),
    date_to: str = Query(...),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    invs = db.query(models.InvoiceDB).filter(
        models.InvoiceDB.invoice_date >= datetime.fromisoformat(date_from),
        models.InvoiceDB.invoice_date <= datetime.fromisoformat(date_to),
    ).all()

    vendor_data = {}
    for inv in invs:
        vname = inv.vendor_name
        if vname not in vendor_data:
            vendor_data[vname] = {
                "vendor_name": vname, "vendor_id": inv.vendor_id,
                "total_invoices": 0, "total_amount": 0, "total_gst": 0,
                "total_tds": 0, "total_paid": 0, "pending_amount": 0,
                "total_gross_amount": 0, "total_net_payable": 0, "outstanding_amount": 0,
                "approved_invoices": 0, "rejected_invoices": 0, "pending_invoices": 0,
            }
        vd = vendor_data[vname]
        vd["total_invoices"] += 1
        vd["total_amount"] += inv.amount
        vd["total_gst"] += inv.gst_tax_amount or 0
        vd["total_tds"] += inv.tds_amount or 0
        vd["total_paid"] += inv.paid_amount or 0
        vd["total_gross_amount"] += _gross(inv)
        vd["total_net_payable"] += _net(inv)
        if inv.status in (models.InvoiceStatus.APPROVED, models.InvoiceStatus.SENT_TO_ACCOUNTANT, models.InvoiceStatus.PAYMENT_DONE):
            vd["approved_invoices"] += 1
        elif inv.status == models.InvoiceStatus.REJECTED:
            vd["rejected_invoices"] += 1
        elif inv.status in (models.InvoiceStatus.UPLOADED, models.InvoiceStatus.PENDING_APPROVAL):
            vd["pending_invoices"] += 1
    for vd in vendor_data.values():
        vd["pending_amount"] = round(vd["total_net_payable"] - vd["total_paid"], 2)
        vd["outstanding_amount"] = round(vd["total_net_payable"] - vd["total_paid"], 2)
        for k in ["total_amount", "total_gst", "total_tds", "total_paid", "total_gross_amount", "total_net_payable"]:
            vd[k] = round(vd[k], 2)

    vendors_list = sorted(vendor_data.values(), key=lambda x: x["total_amount"], reverse=True)
    return {
        "date_from": date_from, "date_to": date_to,
        "vendors": vendors_list,
        "total_invoices": len(invs),
        "total_invoice_amount": round(sum(i.amount for i in invs), 2),
        "total_gst_amount": round(sum(i.gst_tax_amount or 0 for i in invs), 2),
        "total_gross_amount": round(sum(_gross(i) for i in invs), 2),
        "total_tds_amount": round(sum(i.tds_amount or 0 for i in invs), 2),
        "total_net_payable": round(sum(_net(i) for i in invs), 2),
        "total_paid": round(sum(i.paid_amount or 0 for i in invs), 2),
        "outstanding_amount": round(sum(_net(i) for i in invs) - sum(i.paid_amount or 0 for i in invs), 2),
    }


@app.get("/export/vendor-wise-excel")
def export_vendor_wise_excel(
    year: int = Query(..., ge=2020, le=2050),
    month: int = Query(..., ge=1, le=12),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    invs = db.query(models.InvoiceDB).filter(
        extract("year", models.InvoiceDB.invoice_date) == year,
        extract("month", models.InvoiceDB.invoice_date) == month,
    ).order_by(models.InvoiceDB.vendor_name.asc()).all()
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    wb = Workbook()
    ws = wb.active
    ws.title = f"Vendor Wise {calendar.month_name[month]} {year}"
    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="0A2540", end_color="0A2540", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    headers = ["Vendor Name", "Vendor ID", "Invoice #", "Voucher #", "Invoice Date",
               "Amount", "GST Amount", "TDS Amount", "Paid Amount", "Status"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = thin_border
    for row, inv in enumerate(invs, 2):
        data = [
            inv.vendor_name, inv.vendor_id or "", inv.invoice_number, inv.voucher_number,
            inv.invoice_date.strftime("%Y-%m-%d") if inv.invoice_date else "",
            inv.amount, inv.gst_tax_amount or 0, inv.tds_amount or 0,
            inv.paid_amount or 0, inv.status.value,
        ]
        for col, val in enumerate(data, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.border = thin_border
            if col in (6, 7, 8, 9):
                cell.number_format = '#,##0.00'
    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return StreamingResponse(stream, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename=Vendor_Wise_{calendar.month_name[month]}_{year}.xlsx"})


@app.get("/export/vendor-wise-csv")
def export_vendor_wise_csv(
    year: int = Query(..., ge=2020, le=2050),
    month: int = Query(..., ge=1, le=12),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    import csv
    invs = db.query(models.InvoiceDB).filter(
        extract("year", models.InvoiceDB.invoice_date) == year,
        extract("month", models.InvoiceDB.invoice_date) == month,
    ).order_by(models.InvoiceDB.vendor_name.asc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Vendor Name", "Vendor ID", "Invoice #", "Voucher #", "Invoice Date",
                      "Amount", "GST Amount", "TDS Amount", "Paid Amount", "Status"])
    for inv in invs:
        writer.writerow([
            inv.vendor_name, inv.vendor_id or "", inv.invoice_number, inv.voucher_number,
            inv.invoice_date.strftime("%Y-%m-%d") if inv.invoice_date else "",
            inv.amount, inv.gst_tax_amount or 0, inv.tds_amount or 0,
            inv.paid_amount or 0, inv.status.value,
        ])
    stream = io.BytesIO(output.getvalue().encode("utf-8"))
    stream.seek(0)
    return StreamingResponse(stream, media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=vendor_wise_report.csv"})


@app.post("/invoices/upload", response_model=schemas.InvoiceOut)
def upload_invoice(
    vendor_id: Optional[int] = Form(None),
    vendor_name: str = Form(...),
    vendor_email: Optional[str] = Form(None),
    invoice_number: str = Form(...),
    invoice_date: str = Form(...),
    due_date: str = Form(...),
    amount: float = Form(...),
    gst_tax_percent: float = Form(0.0),
    tds_percent: float = Form(0.0),
    notes: Optional[str] = Form(None),
    selected_approver_id: Optional[int] = Form(None),
    selected_approver2_id: Optional[int] = Form(None),
    selected_approver3_id: Optional[int] = Form(None),
    attachment: UploadFile = File(None),
    user: models.UserDB = Depends(require_roles(models.UserRole.UPLOADER, models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    attachment_path = None
    if attachment:
        safe_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{attachment.filename}"
        attachment_path = os.path.join(UPLOAD_DIR, safe_name)
        with open(attachment_path, "wb") as f:
            f.write(attachment.file.read())

    payload = {
        "vendor_id": vendor_id, "vendor_name": vendor_name, "vendor_email": vendor_email,
        "invoice_number": invoice_number,
        "invoice_date": datetime.fromisoformat(invoice_date),
        "due_date": datetime.fromisoformat(due_date),
        "amount": amount, "gst_tax_percent": gst_tax_percent,
        "tds_percent": tds_percent, "notes": notes,
        "selected_approver_id": selected_approver_id,
        "selected_approver2_id": selected_approver2_id,
        "selected_approver3_id": selected_approver3_id,
    }
    return workflows.upload_invoice(db, user, payload, attachment_path)


@app.get("/invoices", response_model=schemas.InvoiceListOut)
def list_invoices(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(models.InvoiceDB)
    if user.role != models.UserRole.ADMIN:
        conds = []
        if has_role(user, models.UserRole.UPLOADER):
            conds.append(models.InvoiceDB.uploaded_by_id == user.id)
        if has_role(user, models.UserRole.APPROVER):
            conds.append((models.InvoiceDB.selected_approver_id == user.id) | (models.InvoiceDB.selected_approver2_id == user.id) | (models.InvoiceDB.selected_approver3_id == user.id))
        if has_role(user, models.UserRole.ACCOUNTANT):
            conds.append(models.InvoiceDB.status.in_([
                models.InvoiceStatus.SENT_TO_ACCOUNTANT,
                models.InvoiceStatus.PAYMENT_DONE,
            ]))
        if conds:
            from sqlalchemy import or_
            q = q.filter(or_(*conds))
    if status:
        valid_statuses = {s.value for s in models.InvoiceStatus}
        if status in valid_statuses:
            q = q.filter(models.InvoiceDB.status == status)
        else:
            raise HTTPException(400, f"Invalid status '{status}'. Valid: {valid_statuses}")
    total = q.count()
    invs = q.order_by(models.InvoiceDB.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return schemas.InvoiceListOut(invoices=invs, total=total, page=page, page_size=page_size)


@app.get("/invoices/{invoice_id}", response_model=schemas.InvoiceOut)
def get_invoice(invoice_id: int, user: models.UserDB = Depends(get_current_user),
                db: Session = Depends(get_db)):
    inv = db.query(models.InvoiceDB).filter(models.InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    return inv


@app.post("/invoices/{invoice_id}/approve", response_model=schemas.InvoiceOut)
def approve(invoice_id: int, payload: schemas.ApprovalAction,
            user: models.UserDB = Depends(require_roles(models.UserRole.APPROVER, models.UserRole.ADMIN)),
            db: Session = Depends(get_db)):
    return workflows.approver_approve(db, user, invoice_id, payload.comment)


@app.post("/invoices/{invoice_id}/reject", response_model=schemas.InvoiceOut)
def reject(invoice_id: int, payload: schemas.ApprovalAction,
           user: models.UserDB = Depends(require_roles(models.UserRole.APPROVER, models.UserRole.ADMIN)),
           db: Session = Depends(get_db)):
    return workflows.approver_reject(db, user, invoice_id, payload.comment or "")


@app.post("/invoices/{invoice_id}/pay", response_model=schemas.InvoiceOut)
def process_payment(
    invoice_id: int,
    payment_date: str = Form(...),
    payment_mode: str = Form(...),
    transaction_number: str = Form(...),
    paid_amount: float = Form(...),
    remaining_balance: float = Form(...),
    accountant_comment: Optional[str] = Form(None),
    proof: UploadFile = File(None),
    user: models.UserDB = Depends(require_roles(models.UserRole.ACCOUNTANT, models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    proof_path = None
    if proof:
        safe_name = f"PAY_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{proof.filename}"
        proof_path = os.path.join(UPLOAD_DIR, safe_name)
        with open(proof_path, "wb") as f:
            f.write(proof.file.read())
    pdata = {
        "payment_date": datetime.fromisoformat(payment_date),
        "payment_mode": payment_mode, "transaction_number": transaction_number,
        "paid_amount": paid_amount, "remaining_balance": remaining_balance,
        "accountant_comment": accountant_comment,
    }
    return workflows.accountant_process_payment(db, user, invoice_id, pdata, proof_path)


@app.get("/invoices/{invoice_id}/voucher")
def download_voucher(invoice_id: int, user: models.UserDB = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    from .pdf_generator import generate_voucher_pdf
    from .config import VOUCHER_DIR
    inv = db.query(models.InvoiceDB).filter(models.InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    cached_path = os.path.join(VOUCHER_DIR, f"VOUCHER_{inv.voucher_number}.pdf")
    if os.path.exists(cached_path):
        workflows._log(db, inv, user, "Download Voucher (cached)", os.path.basename(cached_path))
        return FileResponse(cached_path, media_type="application/pdf",
                            filename=os.path.basename(cached_path))
    uploader = db.query(models.UserDB).filter(models.UserDB.id == inv.uploaded_by_id).first()
    approver = db.query(models.UserDB).filter(models.UserDB.id == inv.approved_by_id).first()
    payer = db.query(models.UserDB).filter(models.UserDB.id == inv.paid_by_id).first()
    pdf_path = generate_voucher_pdf(inv, uploader, approver, payer, VOUCHER_DIR)
    workflows._log(db, inv, user, "Download Voucher", os.path.basename(pdf_path))
    return FileResponse(pdf_path, media_type="application/pdf",
                        filename=os.path.basename(pdf_path))


@app.get("/invoices/{invoice_id}/attachment")
def download_attachment(invoice_id: int, user: models.UserDB = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    inv = db.query(models.InvoiceDB).filter(models.InvoiceDB.id == invoice_id).first()
    if not inv or not inv.invoice_attachment_path:
        raise HTTPException(404, "No attachment")
    return FileResponse(inv.invoice_attachment_path,
                        filename=os.path.basename(inv.invoice_attachment_path))


@app.get("/invoices/{invoice_id}/payment-proof")
def download_proof(invoice_id: int, user: models.UserDB = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    inv = db.query(models.InvoiceDB).filter(models.InvoiceDB.id == invoice_id).first()
    if not inv or not inv.payment_proof_path:
        raise HTTPException(404, "No payment proof")
    return FileResponse(inv.payment_proof_path,
                        filename=os.path.basename(inv.payment_proof_path))


@app.get("/invoices/{invoice_id}/history", response_model=List[schemas.AuditLogOut])
def get_history(invoice_id: int, user: models.UserDB = Depends(get_current_user),
                db: Session = Depends(get_db)):
    logs = workflows.get_invoice_history(db, invoice_id)
    return [schemas.AuditLogOut.from_log(l) for l in logs]


@app.get("/approvers", response_model=List[schemas.UserOut])
def list_approvers(
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [schemas.UserOut.from_user(u) for u in db.query(models.UserDB).filter(
        models.UserDB.role == models.UserRole.APPROVER,
        models.UserDB.is_active == True,
    ).all()]


@app.get("/admin/users", response_model=List[schemas.UserOut])
def list_users(_: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
               db: Session = Depends(get_db)):
    return [schemas.UserOut.from_user(u) for u in db.query(models.UserDB).all()]


@app.get("/admin/reports/summary")
def reports_summary(_: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
                    db: Session = Depends(get_db)):
    invs = db.query(models.InvoiceDB).all()
    total_amount = sum(i.amount for i in invs)
    paid_amount = sum(i.paid_amount or 0 for i in invs if i.paid_amount)
    return {
        "total_invoices": len(invs),
        "pending_approval": len([i for i in invs if i.status == models.InvoiceStatus.PENDING_APPROVAL]),
        "approved": len([i for i in invs if i.status == models.InvoiceStatus.APPROVED]),
        "rejected": len([i for i in invs if i.status == models.InvoiceStatus.REJECTED]),
        "sent_to_accountant": len([i for i in invs if i.status == models.InvoiceStatus.SENT_TO_ACCOUNTANT]),
        "total_invoice_amount": round(total_amount, 2),
        "total_paid_amount": round(paid_amount, 2),
    }


@app.post("/admin/users", response_model=schemas.UserOut)
def admin_create_user(payload: schemas.UserCreate,
                      _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
                      db: Session = Depends(get_db)):
    if db.query(models.UserDB).filter(models.UserDB.email == payload.email).first():
        raise HTTPException(400, "Email already registered")
    u = models.UserDB(
        email=payload.email, full_name=payload.full_name,
        hashed_password=hash_password(payload.password), role=payload.role,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return schemas.UserOut.from_user(u)


@app.put("/admin/invoices/{invoice_id}", response_model=schemas.InvoiceOut)
def admin_update_invoice(invoice_id: int, payload: schemas.InvoiceUpdate,
                         _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
                         db: Session = Depends(get_db)):
    inv = db.query(models.InvoiceDB).filter(models.InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    update_data = payload.model_dump(exclude_unset=True)
    if "invoice_date" in update_data and isinstance(update_data["invoice_date"], str):
        update_data["invoice_date"] = datetime.fromisoformat(update_data["invoice_date"])
    if "due_date" in update_data and isinstance(update_data["due_date"], str):
        update_data["due_date"] = datetime.fromisoformat(update_data["due_date"])
    if "amount" in update_data or "gst_tax_percent" in update_data or "tds_percent" in update_data:
        amt = update_data.get("amount", inv.amount)
        gst_pct = update_data.get("gst_tax_percent", inv.gst_tax_percent)
        tds_pct = update_data.get("tds_percent", inv.tds_percent)
        update_data["gst_tax_amount"] = round(amt * gst_pct / 100.0, 2)
        update_data["tds_amount"] = round(amt * tds_pct / 100.0, 2)
    for k, v in update_data.items():
        setattr(inv, k, v)
    db.commit()
    db.refresh(inv)
    return inv


@app.delete("/admin/invoices/{invoice_id}")
def admin_delete_invoice(invoice_id: int,
                         _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
                         db: Session = Depends(get_db)):
    inv = db.query(models.InvoiceDB).filter(models.InvoiceDB.id == invoice_id).first()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    if inv.invoice_attachment_path and os.path.exists(inv.invoice_attachment_path):
        os.remove(inv.invoice_attachment_path)
    if inv.payment_proof_path and os.path.exists(inv.payment_proof_path):
        os.remove(inv.payment_proof_path)
    db.delete(inv)
    db.commit()
    return {"ok": True, "message": f"Invoice {inv.invoice_number} deleted"}


@app.get("/admin/backup")
def admin_backup(_: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
                 db: Session = Depends(get_db)):
    import zipfile, io, shutil
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        db_path = db.get_bind().url.database
        if db_path and os.path.exists(db_path):
            zf.write(db_path, os.path.basename(db_path))
        for dname, label in [(UPLOAD_DIR, "uploads"), (VOUCHER_DIR, "vouchers")]:
            if os.path.isdir(dname):
                for root, _dirs, files in os.walk(dname):
                    for f in files:
                        fp = os.path.join(root, f)
                        arcname = os.path.join(label, os.path.relpath(fp, dname))
                        zf.write(fp, arcname)
    buf.seek(0)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return StreamingResponse(buf, media_type="application/zip",
                             headers={"Content-Disposition": f"attachment; filename=invoiceflow_backup_{ts}.zip"})


# ============ Admin: Test Email ============
@app.post("/admin/test-email")
def admin_test_email(
    to_email: str = Form(...),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    body_html = emails._wrap(
        "🧪 Test Email",
        f"<p style='margin:0;font-size:14px;color:#1f2937;'>This is a test email from <strong>InvoiceFlow</strong>.</p>"
        f"<p style='margin:12px 0 0;font-size:14px;color:#1f2937;'>If you received this, SMTP / OAuth email delivery is working correctly.</p>"
        f"<p style='margin:12px 0 0;font-size:12px;color:#64748b;'>Sent at: {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')}</p>",
    )
    ok, info = emails.send_email(db, None, to_email, "InvoiceFlow — Test Email", body_html)
    if ok:
        return {"ok": True, "message": f"Test email sent via {info}"}
    return {"ok": False, "message": f"Email delivery failed: {info}"}


# ============ Search ============
@app.get("/search", response_model=schemas.SearchResult)
def search_invoices(
    q: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pattern = f"%{q}%"
    q_query = db.query(models.InvoiceDB).filter(
        (models.InvoiceDB.invoice_number.ilike(pattern)) |
        (models.InvoiceDB.voucher_number.ilike(pattern)) |
        (models.InvoiceDB.vendor_name.ilike(pattern)) |
        (models.InvoiceDB.vendor_email.ilike(pattern)) |
        (models.InvoiceDB.transaction_number.ilike(pattern)) |
        (models.InvoiceDB.notes.ilike(pattern)) |
        (models.InvoiceDB.approval_comments.ilike(pattern)) |
        (models.InvoiceDB.rejection_reason.ilike(pattern)) |
        (models.InvoiceDB.accountant_comment.ilike(pattern))
    )
    # Role-based filtering
    if user.role != models.UserRole.ADMIN:
        conds = []
        if has_role(user, models.UserRole.UPLOADER):
            conds.append(models.InvoiceDB.uploaded_by_id == user.id)
        if has_role(user, models.UserRole.APPROVER):
            conds.append((models.InvoiceDB.selected_approver_id == user.id) | (models.InvoiceDB.selected_approver2_id == user.id) | (models.InvoiceDB.selected_approver3_id == user.id))
        if has_role(user, models.UserRole.ACCOUNTANT):
            conds.append(models.InvoiceDB.status.in_([
                models.InvoiceStatus.SENT_TO_ACCOUNTANT,
                models.InvoiceStatus.PAYMENT_DONE,
            ]))
        if conds:
            from sqlalchemy import or_
            q_query = q_query.filter(or_(*conds))
    # Amount search
    try:
        amt = float(q)
        q_query = q_query.filter(models.InvoiceDB.amount == amt)
    except ValueError:
        pass
    # Status search
    status_match = [s.value for s in models.InvoiceStatus if q.lower() in s.value.lower()]
    if status_match:
        q_query = q_query.filter(models.InvoiceDB.status.in_(status_match))
    # Name search from users table
    user_ids = [u.id for u in db.query(models.UserDB).filter(
        models.UserDB.full_name.ilike(pattern) | models.UserDB.email.ilike(pattern)
    ).all()]
    if user_ids:
        q_query = q_query.filter(
            (models.InvoiceDB.uploaded_by_id.in_(user_ids)) |
            (models.InvoiceDB.approved_by_id.in_(user_ids)) |
            (models.InvoiceDB.paid_by_id.in_(user_ids))
        )
    total = q_query.count()
    invs = q_query.order_by(models.InvoiceDB.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    return schemas.SearchResult(invoices=invs, total=total, page=page, per_page=per_page)


# ============ Advanced Filter ============
@app.get("/invoices/filter", response_model=List[schemas.InvoiceOut])
def filter_invoices(
    status: Optional[str] = None,
    vendor: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    fy: Optional[str] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
    accountant_id: Optional[int] = None,
    approver_id: Optional[int] = None,
    payment_mode: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(models.InvoiceDB)
    if status:
        q = q.filter(models.InvoiceDB.status == status)
    if vendor:
        q = q.filter(models.InvoiceDB.vendor_name.ilike(f"%{vendor}%"))
    if date_from:
        q = q.filter(models.InvoiceDB.invoice_date >= datetime.fromisoformat(date_from))
    if date_to:
        q = q.filter(models.InvoiceDB.invoice_date <= datetime.fromisoformat(date_to))
    if fy:
        parts = fy.replace("FY ", "").split("-")
        if len(parts) == 2:
            start_year = int(parts[0])
            q = q.filter(models.InvoiceDB.invoice_date >= datetime(start_year, 4, 1))
            q = q.filter(models.InvoiceDB.invoice_date < datetime(start_year + 1, 4, 1))
    if month and year:
        q = q.filter(extract("month", models.InvoiceDB.invoice_date) == month)
        q = q.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    elif year:
        q = q.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    if accountant_id:
        q = q.filter(models.InvoiceDB.paid_by_id == accountant_id)
    if approver_id:
        q = q.filter(models.InvoiceDB.approved_by_id == approver_id)
    if payment_mode:
        q = q.filter(models.InvoiceDB.payment_mode == payment_mode)
    if min_amount is not None:
        q = q.filter(models.InvoiceDB.amount >= min_amount)
    if max_amount is not None:
        q = q.filter(models.InvoiceDB.amount <= max_amount)
    if user.role != models.UserRole.ADMIN:
        conds = []
        if has_role(user, models.UserRole.UPLOADER):
            conds.append(models.InvoiceDB.uploaded_by_id == user.id)
        if has_role(user, models.UserRole.APPROVER):
            conds.append((models.InvoiceDB.selected_approver_id == user.id) | (models.InvoiceDB.selected_approver2_id == user.id) | (models.InvoiceDB.selected_approver3_id == user.id))
        if has_role(user, models.UserRole.ACCOUNTANT):
            conds.append(models.InvoiceDB.status.in_([
                models.InvoiceStatus.SENT_TO_ACCOUNTANT,
                models.InvoiceStatus.PAYMENT_DONE,
            ]))
        if conds:
            from sqlalchemy import or_
            q = q.filter(or_(*conds))
    return q.order_by(models.InvoiceDB.created_at.desc()).all()


# ============ Monthly Report ============
@app.get("/reports/monthly")
def monthly_report(
    year: int = Query(..., ge=2020, le=2050),
    month: int = Query(..., ge=1, le=12),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    invs = db.query(models.InvoiceDB).filter(
        extract("year", models.InvoiceDB.invoice_date) == year,
        extract("month", models.InvoiceDB.invoice_date) == month,
    ).all()
    month_name = calendar.month_name[month]

    vendor_summary = {}
    accountant_summary = {}
    for inv in invs:
        vs = vendor_summary.setdefault(inv.vendor_name, {"count": 0, "amount": 0, "gst": 0, "tds": 0})
        vs["count"] += 1
        vs["amount"] += inv.amount
        vs["gst"] += inv.gst_tax_amount or 0
        vs["tds"] += inv.tds_amount or 0
        if inv.paid_by_id:
            payer = db.query(models.UserDB).filter(models.UserDB.id == inv.paid_by_id).first()
            name = payer.full_name or payer.email if payer else "Unknown"
            acs = accountant_summary.setdefault(name, {"count": 0, "paid": 0})
            acs["count"] += 1
            acs["paid"] += inv.paid_amount or 0

    return {
        "year": year, "month": month, "month_name": month_name,
        "total_invoices": len(invs),
        "approved_invoices": len([i for i in invs if i.status == models.InvoiceStatus.APPROVED]),
        "rejected_invoices": len([i for i in invs if i.status == models.InvoiceStatus.REJECTED]),
        "paid_invoices": len([i for i in invs if i.paid_amount]),
        "pending_approval": len([i for i in invs if i.status == models.InvoiceStatus.PENDING_APPROVAL]),
        "pending_payment": len([i for i in invs if i.status == models.InvoiceStatus.SENT_TO_ACCOUNTANT]),
        "total_invoice_amount": round(sum(i.amount for i in invs), 2),
        "total_gst_amount": round(sum(i.gst_tax_amount or 0 for i in invs), 2),
        "total_gross_amount": round(sum(i.amount + (i.gst_tax_amount or 0) for i in invs), 2),
        "total_tds_amount": round(sum(i.tds_amount or 0 for i in invs), 2),
        "total_net_payable": round(sum(i.amount + (i.gst_tax_amount or 0) - (i.tds_amount or 0) for i in invs), 2),
        "total_paid": round(sum(i.paid_amount or 0 for i in invs), 2),
        "outstanding_amount": round(sum(i.amount + (i.gst_tax_amount or 0) - (i.tds_amount or 0) for i in invs) - sum(i.paid_amount or 0 for i in invs), 2),
        "vendor_summary": vendor_summary,
        "accountant_summary": accountant_summary,
    }


# ============ Financial Year Report ============
def _get_fy_label(dt):
    if dt.month >= 4:
        return f"FY {dt.year}-{dt.year + 1 - 2000:02d}", dt.year, dt.year + 1
    return f"FY {dt.year - 1}-{dt.year - 2000:02d}", dt.year - 1, dt.year


@app.get("/reports/financial-year")
def financial_year_report(
    fy: str = Query(..., description="e.g. FY 2025-26"),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    parts = fy.replace("FY ", "").split("-")
    start_year = int(parts[0])
    end_year = start_year + 1
    invs = db.query(models.InvoiceDB).filter(
        models.InvoiceDB.invoice_date >= datetime(start_year, 4, 1),
        models.InvoiceDB.invoice_date < datetime(end_year, 4, 1),
    ).all()

    vendor_totals = {}
    monthly_breakdown = {}
    payment_mode_breakdown = {}
    for inv in invs:
        vs = vendor_totals.setdefault(inv.vendor_name, {"count": 0, "amount": 0, "paid": 0, "gst": 0, "gross": 0, "tds": 0, "net": 0})
        vs["count"] += 1
        vs["amount"] += inv.amount
        vs["paid"] += inv.paid_amount or 0
        vs["gst"] += inv.gst_tax_amount or 0
        vs["gross"] += _gross(inv)
        vs["tds"] += inv.tds_amount or 0
        vs["net"] += _net(inv)
        m_key = inv.invoice_date.strftime("%b %Y")
        mb = monthly_breakdown.setdefault(m_key, {"count": 0, "amount": 0, "gst": 0, "gross": 0, "tds": 0, "net": 0})
        mb["count"] += 1
        mb["amount"] += inv.amount
        mb["gst"] += inv.gst_tax_amount or 0
        mb["gross"] += _gross(inv)
        mb["tds"] += inv.tds_amount or 0
        mb["net"] += _net(inv)
        if inv.payment_mode:
            payment_mode_breakdown[inv.payment_mode] = payment_mode_breakdown.get(inv.payment_mode, 0) + 1

    total_paid = sum(i.paid_amount or 0 for i in invs)
    total_amount = sum(i.amount for i in invs)
    total_net = sum(_net(i) for i in invs)

    return {
        "fy_label": f"FY {start_year}-{end_year - 2000:02d}",
        "fy_start": start_year, "fy_end": end_year,
        "total_invoices": len(invs),
        "approved_invoices": len([i for i in invs if i.status in (models.InvoiceStatus.APPROVED, models.InvoiceStatus.SENT_TO_ACCOUNTANT)]),
        "rejected_invoices": len([i for i in invs if i.status == models.InvoiceStatus.REJECTED]),
        "total_payments": len([i for i in invs if i.paid_amount]),
        "total_invoice_amount": round(total_amount, 2),
        "total_gst_amount": round(sum(i.gst_tax_amount or 0 for i in invs), 2),
        "total_gross_amount": round(sum(_gross(i) for i in invs), 2),
        "total_tds_amount": round(sum(i.tds_amount or 0 for i in invs), 2),
        "total_net_payable": round(total_net, 2),
        "total_paid": round(total_paid, 2),
        "outstanding_amount": round(total_net - total_paid, 2),
        "vendor_totals": vendor_totals,
        "monthly_breakdown": monthly_breakdown,
        "payment_mode_breakdown": payment_mode_breakdown,
    }


# ============ TDS Monthly Report ============
@app.get("/reports/tds-monthly")
def tds_monthly_report(
    year: int = Query(..., ge=2020, le=2050),
    month: int = Query(..., ge=1, le=12),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    invs = db.query(models.InvoiceDB).filter(
        extract("year", models.InvoiceDB.invoice_date) == year,
        extract("month", models.InvoiceDB.invoice_date) == month,
        models.InvoiceDB.tds_amount > 0,
    ).all()
    month_name = calendar.month_name[month]
    total_tds = round(sum(i.tds_amount or 0 for i in invs), 2)
    return {
        "year": year, "month": month, "month_name": month_name,
        "total_invoices_with_tds": len(invs),
        "total_tds_amount": total_tds,
        "total_invoice_amount": round(sum(i.amount for i in invs), 2),
        "total_gross_amount": round(sum(_gross(i) for i in invs), 2),
        "total_net_payable": round(sum(_net(i) for i in invs), 2),
        "invoices": [
            {
                "id": i.id, "invoice_number": i.invoice_number,
                "vendor_name": i.vendor_name, "amount": i.amount,
                "gst_tax_percent": i.gst_tax_percent,
                "gst_tax_amount": i.gst_tax_amount,
                "gross_amount": _gross(i),
                "tds_percent": i.tds_percent,
                "tds_amount": i.tds_amount,
                "net_payable": _net(i),
                "invoice_date": i.invoice_date.strftime("%Y-%m-%d") if i.invoice_date else "",
                "status": i.status.value,
            }
            for i in invs
        ],
    }


# ============ All Vouchers ============
@app.get("/vouchers")
def list_vouchers(
    search: Optional[str] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
    fy: Optional[str] = None,
    vendor: Optional[str] = None,
    payment_status: Optional[str] = None,
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    invs = db.query(models.InvoiceDB).filter(
        models.InvoiceDB.status == models.InvoiceStatus.PAYMENT_DONE
    )
    if search:
        pattern = f"%{search}%"
        invs = invs.filter(
            (models.InvoiceDB.invoice_number.ilike(pattern)) |
            (models.InvoiceDB.voucher_number.ilike(pattern)) |
            (models.InvoiceDB.vendor_name.ilike(pattern))
        )
    if vendor:
        invs = invs.filter(models.InvoiceDB.vendor_name.ilike(f"%{vendor}%"))
    if month and year:
        invs = invs.filter(extract("month", models.InvoiceDB.invoice_date) == month)
        invs = invs.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    elif fy:
        parts = fy.replace("FY ", "").split("-")
        if len(parts) == 2:
            start_year = int(parts[0])
            invs = invs.filter(models.InvoiceDB.invoice_date >= datetime(start_year, 4, 1))
            invs = invs.filter(models.InvoiceDB.invoice_date < datetime(start_year + 1, 4, 1))
    if payment_status == "paid":
        invs = invs.filter(models.InvoiceDB.paid_amount > 0)
    elif payment_status == "pending":
        invs = invs.filter(
            (models.InvoiceDB.paid_amount == None) | (models.InvoiceDB.paid_amount == 0)
        )

    vouchers = []
    for inv in invs.order_by(models.InvoiceDB.created_at.desc()).all():
        voucher_file = f"VOUCHER_{inv.voucher_number}.pdf"
        voucher_path = os.path.join(VOUCHER_DIR, voucher_file) if os.path.isdir(VOUCHER_DIR) else None
        exists = voucher_path and os.path.exists(voucher_path) if voucher_path else False
        vouchers.append({
            "invoice_id": inv.id,
            "invoice_number": inv.invoice_number,
            "voucher_number": inv.voucher_number,
            "vendor_name": inv.vendor_name,
            "amount": inv.amount,
            "paid_amount": inv.paid_amount or 0,
            "payment_date": inv.payment_date.strftime("%Y-%m-%d") if inv.payment_date else None,
            "payment_mode": inv.payment_mode,
            "invoice_date": inv.invoice_date.strftime("%Y-%m-%d") if inv.invoice_date else None,
            "filename": voucher_file,
            "exists": exists,
            "size": os.path.getsize(voucher_path) if exists else 0,
        })
    return {"vouchers": vouchers, "total": len(vouchers)}


@app.get("/vouchers/download-all")
def download_all_vouchers(
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if os.path.isdir(VOUCHER_DIR):
            for f in os.listdir(VOUCHER_DIR):
                if f.endswith(".pdf"):
                    fp = os.path.join(VOUCHER_DIR, f)
                    zf.write(fp, f)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/zip",
                             headers={"Content-Disposition": "attachment; filename=all_vouchers.zip"})


@app.get("/vouchers/download-selected")
def download_selected_vouchers(
    ids: str = Query(..., description="Comma-separated invoice IDs"),
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    id_list = [int(i.strip()) for i in ids.split(",") if i.strip().isdigit()]
    invs = db.query(models.InvoiceDB).filter(models.InvoiceDB.id.in_(id_list)).all()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for inv in invs:
            voucher_file = f"VOUCHER_{inv.voucher_number}.pdf"
            voucher_path = os.path.join(VOUCHER_DIR, voucher_file) if os.path.isdir(VOUCHER_DIR) else None
            if voucher_path and os.path.exists(voucher_path):
                zf.write(voucher_path, voucher_file)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/zip",
                             headers={"Content-Disposition": "attachment; filename=selected_vouchers.zip"})


# ============ Export Excel/CSV ============
def _export_excel(invoices, title="Report"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]

    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="0A2540", end_color="0A2540", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    headers = [
        "Invoice #", "Voucher #", "Vendor", "Invoice Date", "Due Date",
        "Amount", "GST %", "GST Amount", "TDS %", "TDS Amount",
        "Status", "Payment Mode", "Paid Amount", "Transaction #",
        "Approved By", "Paid By", "Notes",
    ]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border

    for row, inv in enumerate(invoices, 2):
        data = [
            inv.invoice_number, inv.voucher_number, inv.vendor_name,
            inv.invoice_date.strftime("%Y-%m-%d") if inv.invoice_date else "",
            inv.due_date.strftime("%Y-%m-%d") if inv.due_date else "",
            inv.amount, inv.gst_tax_percent, inv.gst_tax_amount,
            inv.tds_percent, inv.tds_amount, inv.status.value,
            inv.payment_mode or "", inv.paid_amount or 0,
            inv.transaction_number or "", "", "", inv.notes or "",
        ]
        for col, val in enumerate(data, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.border = thin_border
            if col in (6, 8, 10, 13):
                cell.number_format = '#,##0.00'

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream


def _export_csv(invoices):
    import csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Invoice #", "Voucher #", "Vendor", "Invoice Date", "Due Date",
        "Amount", "GST %", "GST Amount", "TDS %", "TDS Amount",
        "Status", "Payment Mode", "Paid Amount", "Transaction #", "Notes",
    ])
    for inv in invoices:
        writer.writerow([
            inv.invoice_number, inv.voucher_number, inv.vendor_name,
            inv.invoice_date.strftime("%Y-%m-%d") if inv.invoice_date else "",
            inv.due_date.strftime("%Y-%m-%d") if inv.due_date else "",
            inv.amount, inv.gst_tax_percent, inv.gst_tax_amount,
            inv.tds_percent, inv.tds_amount, inv.status.value,
            inv.payment_mode or "", inv.paid_amount or 0,
            inv.transaction_number or "", inv.notes or "",
        ])
    stream = io.BytesIO(output.getvalue().encode("utf-8"))
    stream.seek(0)
    return stream


@app.get("/export/excel")
def export_excel(
    status: Optional[str] = None,
    fy: Optional[str] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
    vendor: Optional[str] = None,
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    q = db.query(models.InvoiceDB)
    if status:
        q = q.filter(models.InvoiceDB.status == status)
    if fy:
        parts = fy.replace("FY ", "").split("-")
        if len(parts) == 2:
            start_year = int(parts[0])
            q = q.filter(models.InvoiceDB.invoice_date >= datetime(start_year, 4, 1))
            q = q.filter(models.InvoiceDB.invoice_date < datetime(start_year + 1, 4, 1))
    if month and year:
        q = q.filter(extract("month", models.InvoiceDB.invoice_date) == month)
        q = q.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    elif year:
        q = q.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    if vendor:
        q = q.filter(models.InvoiceDB.vendor_name.ilike(f"%{vendor}%"))
    invs = q.order_by(models.InvoiceDB.invoice_date.desc()).all()
    title = f"Invoices_{fy or year or 'All'}"
    stream = _export_excel(invs, title)
    return StreamingResponse(stream, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename={title}.xlsx"})


@app.get("/export/csv")
def export_csv(
    status: Optional[str] = None,
    fy: Optional[str] = None,
    month: Optional[int] = None,
    year: Optional[int] = None,
    vendor: Optional[str] = None,
    _: models.UserDB = Depends(require_roles(models.UserRole.ADMIN, models.UserRole.APPROVER, models.UserRole.ACCOUNTANT)),
    db: Session = Depends(get_db),
):
    q = db.query(models.InvoiceDB)
    if status:
        q = q.filter(models.InvoiceDB.status == status)
    if fy:
        parts = fy.replace("FY ", "").split("-")
        if len(parts) == 2:
            start_year = int(parts[0])
            q = q.filter(models.InvoiceDB.invoice_date >= datetime(start_year, 4, 1))
            q = q.filter(models.InvoiceDB.invoice_date < datetime(start_year + 1, 4, 1))
    if month and year:
        q = q.filter(extract("month", models.InvoiceDB.invoice_date) == month)
        q = q.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    elif year:
        q = q.filter(extract("year", models.InvoiceDB.invoice_date) == year)
    if vendor:
        q = q.filter(models.InvoiceDB.vendor_name.ilike(f"%{vendor}%"))
    invs = q.order_by(models.InvoiceDB.invoice_date.desc()).all()
    stream = _export_csv(invs)
    return StreamingResponse(stream, media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=invoices.csv"})


# ============ Dashboard Widgets ============
@app.get("/dashboard/widgets")
def dashboard_widgets(
    user: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invs_q = db.query(models.InvoiceDB)
    if user.role != models.UserRole.ADMIN:
        conds = []
        if has_role(user, models.UserRole.UPLOADER):
            conds.append(models.InvoiceDB.uploaded_by_id == user.id)
        if has_role(user, models.UserRole.APPROVER):
            conds.append((models.InvoiceDB.selected_approver_id == user.id) | (models.InvoiceDB.selected_approver2_id == user.id) | (models.InvoiceDB.selected_approver3_id == user.id))
        if has_role(user, models.UserRole.ACCOUNTANT):
            conds.append(models.InvoiceDB.status.in_([
                models.InvoiceStatus.SENT_TO_ACCOUNTANT,
                models.InvoiceStatus.PAYMENT_DONE,
            ]))
        if conds:
            from sqlalchemy import or_
            invs_q = invs_q.filter(or_(*conds))
    invs = invs_q.all()
    now = datetime.now(timezone.utc)
    current_month = now.month
    current_year = now.year

    # Exclude rejected invoices from financial calculations
    active_invs = [i for i in invs if i.status != models.InvoiceStatus.REJECTED]
    # Paid invoices (fully paid, status=PAYMENT_DONE)
    paid_invs = [i for i in active_invs if i.status == models.InvoiceStatus.PAYMENT_DONE]

    # Total amounts from non-rejected invoices
    total_invoice_amount = round(sum(i.amount for i in active_invs), 2)
    total_gst_amount = round(sum(i.gst_tax_amount or 0 for i in active_invs), 2)
    total_gross_amount = round(sum(i.amount + (i.gst_tax_amount or 0) for i in active_invs), 2)
    total_tds_amount = round(sum(i.tds_amount or 0 for i in active_invs), 2)
    total_net_payable = round(sum(i.amount + (i.gst_tax_amount or 0) - (i.tds_amount or 0) for i in active_invs), 2)
    total_paid = round(sum(i.paid_amount or 0 for i in paid_invs), 2)
    outstanding_amount = round(total_net_payable - total_paid, 2)

    # Current FY
    if current_month >= 4:
        fy_start_year = current_year
    else:
        fy_start_year = current_year - 1
    fy_invs = [i for i in active_invs if i.invoice_date and i.invoice_date >= datetime(fy_start_year, 4, 1)]
    fy_paid_invs = [i for i in fy_invs if i.status == models.InvoiceStatus.PAYMENT_DONE]

    month_invs = [i for i in active_invs if i.invoice_date and i.invoice_date.month == current_month and i.invoice_date.year == current_year]

    upcoming_due = [i for i in invs if i.due_date and i.due_date.date() >= date.today() and i.status not in (
        models.InvoiceStatus.REJECTED,)]
    upcoming_due.sort(key=lambda x: x.due_date)

    recent = db.query(models.AuditLogDB).order_by(models.AuditLogDB.timestamp.desc()).limit(10).all()

    return {
        "total_invoices": len(invs),
        "total_invoice_amount": total_invoice_amount,
        "total_gst_amount": total_gst_amount,
        "total_gross_amount": total_gross_amount,
        "total_tds_amount": total_tds_amount,
        "total_net_payable": total_net_payable,
        "total_paid": total_paid,
        "outstanding_amount": outstanding_amount,
        "pending_approval": len([i for i in invs if i.status == models.InvoiceStatus.PENDING_APPROVAL]),
        "approved": len([i for i in invs if i.status == models.InvoiceStatus.APPROVED]),
        "rejected": len([i for i in invs if i.status == models.InvoiceStatus.REJECTED]),
        "sent_to_accountant": len([i for i in invs if i.status == models.InvoiceStatus.SENT_TO_ACCOUNTANT]),
        "paid": len([i for i in invs if i.paid_amount]),
        "monthly_gross": round(sum(i.amount + (i.gst_tax_amount or 0) for i in month_invs), 2),
        "monthly_net": round(sum(i.amount + (i.gst_tax_amount or 0) - (i.tds_amount or 0) for i in month_invs), 2),
        "fy_expenses": round(sum(i.amount for i in fy_invs), 2),
        "fy_paid": round(sum(i.paid_amount or 0 for i in fy_paid_invs), 2),
        "fy_outstanding": round(sum(i.amount + (i.gst_tax_amount or 0) - (i.tds_amount or 0) for i in fy_invs) - sum(i.paid_amount or 0 for i in fy_paid_invs), 2),
        "upcoming_due": [
            {"id": i.id, "invoice_number": i.invoice_number, "vendor_name": i.vendor_name,
             "amount": i.amount, "due_date": i.due_date.strftime("%Y-%m-%d")}
            for i in upcoming_due[:5]
        ],
        "recent_activity": [
            {"action": l.action, "details": l.details, "timestamp": l.timestamp.strftime("%Y-%m-%d %H:%M"),
             "user": l.performed_by_email or "System"}
            for l in recent
        ],
    }


# ============ Available FYs ============
@app.get("/reports/available-fys")
def available_fys(
    _: models.UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    earliest = db.query(models.InvoiceDB).order_by(models.InvoiceDB.invoice_date.asc()).first()
    latest = db.query(models.InvoiceDB).order_by(models.InvoiceDB.invoice_date.desc()).first()
    if not earliest or not latest:
        return {"fys": []}
    fys = set()
    for inv in [earliest, latest]:
        dt = inv.invoice_date
        if dt.month >= 4:
            fys.add(f"FY {dt.year}-{dt.year + 1 - 2000:02d}")
        else:
            fys.add(f"FY {dt.year - 1}-{dt.year - 2000:02d}")
    all_fys = []
    start = earliest.invoice_date.year if earliest.invoice_date.month >= 4 else earliest.invoice_date.year - 1
    end = latest.invoice_date.year if latest.invoice_date.month >= 4 else latest.invoice_date.year - 1
    for y in range(start, end + 1):
        all_fys.append(f"FY {y}-{y + 1 - 2000:02d}")
    return {"fys": sorted(set(all_fys), reverse=True)}
