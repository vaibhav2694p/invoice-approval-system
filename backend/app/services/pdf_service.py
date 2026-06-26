from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import os
from typing import Optional
import io

class PDFService:
    def __init__(self):
        self.upload_dir = "uploads"
        self.pdf_dir = "pdfs"
        os.makedirs(self.pdf_dir, exist_ok=True)
    
    def generate_payment_voucher(self, invoice_id: int) -> str:
        # Create PDF filename
        pdf_filename = f"voucher_{invoice_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        pdf_path = os.path.join(self.pdf_dir, pdf_filename)
        
        # Create document
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        story = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            alignment=TA_CENTER,
            spaceAfter=30
        )
        
        # Company header
        company_name = "Your Company"
        company_address = "123 Business Street, Business City, Country"
        company_phone = "+1-234-567-8900"
        company_email = "info@yourcompany.com"
        
        story.append(Paragraph(company_name, title_style))
        story.append(Paragraph(company_address, styles['Normal']))
        story.append(Paragraph(f"Phone: {company_phone} | Email: {company_email}", styles['Normal']))
        story.append(Spacer(1, 0.5 * inch))
        
        # Voucher title
        voucher_style = ParagraphStyle(
            'VoucherTitle',
            parent=styles['Heading1'],
            alignment=TA_CENTER,
            spaceAfter=20
        )
        story.append(Paragraph("PAYMENT VOUCHER", voucher_style))
        
        # Voucher details
        voucher_details = [
            ["Voucher Number:", f"VCH-{invoice_id:04d}"],
            ["Voucher Date:", datetime.now().strftime("%B %d, %Y")],
            ["Payment Status:", "PAID"],
            ["Invoice Number:", f"INV-{invoice_id:04d}"]
        ]
        
        voucher_table = Table(voucher_details, colWidths=[2*inch, 4*inch])
        voucher_table.setStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ])
        story.append(voucher_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Vendor details
        story.append(Paragraph("VENDOR DETAILS", styles['Heading2']))
        vendor_details = [
            ["Vendor Name:", "[Vendor Name]"],
            ["Invoice Date:", "[Invoice Date]"],
            ["Due Date:", "[Due Date]"],
            ["GST/Tax:", "[GST/Tax]%"]
        ]
        
        vendor_table = Table(vendor_details, colWidths=[2.5*inch, 4*inch])
        vendor_table.setStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ])
        story.append(vendor_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Invoice amount
        story.append(Paragraph("AMOUNT DETAILS", styles['Heading2']))
        amount_details = [
            ["Invoice Amount:", "[Invoice Amount]"],
            ["Payment Amount:", "[Payment Amount]"],
            ["Remaining Balance:", "[Remaining Balance]"],
            ["Payment Mode:", "[Payment Mode]"],
            ["Transaction/Reference Number:", "[Transaction Number]"],
            ["Payment Date:", "[Payment Date]"],
            ["Accountant:", "[Accountant Name]"],
            ["Payment Proof:", "[Attached]"]
        ]
        
        amount_table = Table(amount_details, colWidths=[2.5*inch, 4*inch])
        amount_table.setStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ])
        story.append(amount_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Director approval
        story.append(Paragraph("DIRECTOR APPROVAL", styles['Heading2']))
        approval_details = [
            ["Approval Status:", "[Approved/Rejected]"],
            ["Approval Comments:", "[Comments]"],
            ["Approved By:", "[Director Name]"],
            ["Approval Date:", "[Approval Date]"],
        ]
        
        approval_table = Table(approval_details, colWidths=[2.5*inch, 4*inch])
        approval_table.setStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ])
        story.append(approval_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Notes
        story.append(Paragraph("NOTES", styles['Heading2']))
        story.append(Paragraph("[Invoice Notes/Comments]", styles['Normal']))
        story.append(Spacer(1, 0.5 * inch))
        
        # Footer
        story.append(Paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        story.append(Paragraph(f"Generated by: System", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        return pdf_path
    
    def generate_invoice_pdf(self, invoice_id: int) -> str:
        # Similar implementation for invoice PDF
        pdf_filename = f"invoice_{invoice_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        pdf_path = os.path.join(self.pdf_dir, pdf_filename)
        
        # Create document
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        story = []
        
        # Styles
        styles = getSampleStyleSheet()
        
        # Build PDF content
        story.append(Paragraph(f"Invoice #{invoice_id}", styles['Heading1']))
        story.append(Spacer(1, 0.3 * inch))
        story.append(Paragraph("Invoice PDF content would go here", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        return pdf_path