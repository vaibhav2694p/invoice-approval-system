from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
from datetime import datetime
import uuid

from app.database import get_db
from app.models import Invoice, User, Attachment, Approval, Payment
from app.schemas import InvoiceCreate, Invoice, InvoiceUpdate, Attachment, ApprovalCreate, PaymentCreate
from app.services.email_service import EmailService
from app.services.pdf_service import PDFService

router = APIRouter(prefix="/api/v1", tags=["Invoices"])

@router.post("/invoices")
async def create_invoice(
    invoice: InvoiceCreate,
    uploader_id: int,
    attachments: List[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    # Generate voucher number
    voucher_number = f"INV-{datetime.now().year}-{str(uuid.uuid4())[:8]}"
    
    # Create invoice
    db_invoice = Invoice(
        voucher_number=voucher_number,
        **invoice.dict(),
        uploader_id=uploader_id,
        status="uploaded"
    )
    
    db.add(db_invoice)
    db.commit()
    db.refresh(db_invoice)
    
    # Handle attachments
    if attachments:
        for attachment in attachments:
            file_path = f"uploads/{voucher_number}/{attachment.filename}"
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, "wb") as f:
                content = await attachment.read()
                f.write(content)
            
            db_attachment = Attachment(
                filename=attachment.filename,
                file_path=file_path,
                file_type=attachment.content_type,
                invoice_id=db_invoice.id
            )
            db.add(db_attachment)
    
    db.commit()
    
    # Send notification to director
    email_service = EmailService()
    await email_service.send_invoice_for_approval(db_invoice.id, uploader_id)
    
    return db_invoice

@router.get("/invoices/{invoice_id}")
async def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice

@router.get("/invoices")
async def list_invoices(db: Session = Depends(get_db)):
    return db.query(Invoice).all()

@router.put("/invoices/{invoice_id}")
async def update_invoice(invoice_id: int, invoice_update: InvoiceUpdate, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    for key, value in invoice_update.dict(exclude_unset=True).items():
        setattr(invoice, key, value)
    
    db.commit()
    db.refresh(invoice)
    return invoice

@router.post("/invoices/{invoice_id}/approve")
async def approve_invoice(invoice_id: int, approval: ApprovalCreate, director_id: int, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status != "pending_approval":
        raise HTTPException(status_code=400, detail="Invoice is not pending approval")
    
    # Create approval record
    db_approval = Approval(
        invoice_id=invoice_id,
        director_id=director_id,
        status=approval.status,
        comments=approval.comments
    )
    db.add(db_approval)
    
    # Update invoice status
    if approval.status == "approved":
        invoice.status = "sent_to_accountant"
        # Send notification to accountant
        email_service = EmailService()
        await email_service.send_invoice_to_accountant(invoice_id, director_id)
    else:
        invoice.status = "rejected"
        # Send notification to uploader
        email_service = EmailService()
        await email_service.send_rejection_notification(invoice_id, director_id, approval.comments)
    
    db.commit()
    db.refresh(invoice)
    return invoice

@router.post("/invoices/{invoice_id}/pay")
async def process_payment(
    invoice_id: int, 
    payment: PaymentCreate, 
    accountant_id: int,
    payment_proof: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status != "sent_to_accountant":
        raise HTTPException(status_code=400, detail="Invoice is not sent to accountant")
    
    # Handle payment proof attachment
    payment_proof_path = None
    if payment_proof:
        payment_proof_path = f"payment_proofs/{invoice_id}/{payment_proof.filename}"
        os.makedirs(os.path.dirname(payment_proof_path), exist_ok=True)
        
        with open(payment_proof_path, "wb") as f:
            content = await payment_proof.read()
            f.write(content)
    
    # Create payment record
    db_payment = Payment(
        invoice_id=invoice_id,
        accountant_id=accountant_id,
        **payment.dict(),
        payment_proof_path=payment_proof_path
    )
    db.add(db_payment)
    
    # Update invoice status
    invoice.status = "paid"
    
    db.commit()
    db.refresh(invoice)
    
    # Generate PDF voucher
    pdf_service = PDFService()
    pdf_path = await pdf_service.generate_payment_voucher(invoice_id)
    
    # Send notification to uploader
    email_service = EmailService()
    await email_service.send_payment_confirmation(invoice_id, accountant_id)
    
    return {"invoice": invoice, "payment": db_payment, "pdf_path": pdf_path}