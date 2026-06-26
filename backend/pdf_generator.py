"""InvoiceFlow branded Payment Voucher PDF generator."""
import os
from datetime import datetime
from fpdf import FPDF
from .config import settings, LOGO_ABS


BRAND_BLUE = (10, 37, 64)
BRAND_LIGHT = (30, 74, 122)
BRAND_GREY = (100, 116, 139)
BRAND_BG = (246, 249, 252)


class VoucherPDF(FPDF):
    def header(self):
        self.set_fill_color(*BRAND_BLUE)
        self.rect(0, 0, 210, 38, "F")

        if os.path.exists(LOGO_ABS):
            try:
                self.image(LOGO_ABS, 10, 6, 50)
            except Exception:
                self._header_text_fallback()
        else:
            self._header_text_fallback()

        self.set_xy(110, 10)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 6, settings.COMPANY_NAME.upper(), ln=2)
        self.set_font("Helvetica", "", 8)
        self.cell(0, 5, settings.COMPANY_TAGLINE, ln=2)
        self.set_font("Helvetica", "", 7)
        self.cell(0, 4, settings.COMPANY_PHONE + "  |  " + settings.COMPANY_EMAIL, ln=1)

        self.set_y(45)
        self.set_text_color(0, 0, 0)

    def _header_text_fallback(self):
        self.set_xy(10, 10)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 8, settings.COMPANY_NAME.upper(), ln=2)
        self.set_font("Helvetica", "", 9)
        self.cell(0, 5, settings.COMPANY_TAGLINE, ln=1)
        self.set_y(30)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-22)
        self.set_draw_color(*BRAND_GREY)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_y(-18)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*BRAND_GREY)
        self.cell(0, 5, f"{settings.COMPANY_NAME}  |  {settings.COMPANY_ADDRESS}", align="C", ln=1)
        self.cell(0, 4, f"Phone: {settings.COMPANY_PHONE}  |  Email: {settings.COMPANY_EMAIL}  |  {settings.COMPANY_WEBSITE}", align="C")

    def section_title(self, title):
        self.set_fill_color(*BRAND_BG)
        self.set_text_color(*BRAND_BLUE)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, f"   {title}", ln=1, fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def two_col(self, label, value, label2=None, value2=None):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*BRAND_GREY)
        self.cell(48, 7, f"{label}:", border=0)
        self.set_text_color(0, 0, 0)
        self.set_font("Helvetica", "", 9)
        self.cell(52, 7, str(value), border=0)
        if label2:
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(*BRAND_GREY)
            self.cell(38, 7, f"{label2}:", border=0)
            self.set_text_color(0, 0, 0)
            self.set_font("Helvetica", "", 9)
            self.cell(52, 7, str(value2), border=0)
        self.ln(7)


def _fmt_date(dt):
    return dt.strftime("%d %b %Y") if dt else "N/A"


def _money(x):
    try:
        return f"Rs.{float(x):,.2f}"
    except Exception:
        return "N/A"


def generate_voucher_pdf(invoice, uploader, approver, payer, save_dir: str) -> str:
    pdf = VoucherPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*BRAND_BLUE)
    pdf.cell(0, 12, "PAYMENT VOUCHER", ln=1, align="C")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*BRAND_GREY)
    pdf.cell(0, 5, f"Voucher No: {invoice.voucher_number}", ln=1, align="C")
    pdf.cell(0, 5, f"Voucher Date: {_fmt_date(datetime.now())}", ln=1, align="C")
    pdf.ln(4)

    pdf.section_title("VENDOR DETAILS")
    pdf.two_col("Vendor Name", invoice.vendor_name, "Vendor Email", invoice.vendor_email or "N/A")
    pdf.ln(2)

    pdf.section_title("INVOICE DETAILS")
    pdf.two_col("Invoice Number", invoice.invoice_number, "Invoice Amount", _money(invoice.amount))
    pdf.two_col("Invoice Date", _fmt_date(invoice.invoice_date), "Due Date", _fmt_date(invoice.due_date))
    gross = invoice.amount + (invoice.gst_tax_amount or 0)
    net = gross - (invoice.tds_amount or 0)
    pdf.two_col("GST / Tax", f"{invoice.gst_tax_percent}% ({_money(invoice.gst_tax_amount)})",
                "Gross Amount", _money(gross))
    pdf.two_col("TDS", f"{invoice.tds_percent}% ({_money(invoice.tds_amount)})",
                "Net Payable", _money(net))
    if invoice.notes:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*BRAND_GREY)
        pdf.cell(48, 7, "Notes:", border=0)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 7, invoice.notes)
    pdf.ln(2)

    pdf.section_title("APPROVAL DETAILS")
    pdf.two_col("Status", invoice.status.value, "Approved By", approver.full_name if approver else "N/A")
    pdf.two_col("Approved On", _fmt_date(invoice.approved_at), "Approver Email",
                approver.email if approver else "N/A")
    if invoice.approval_comments:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*BRAND_GREY)
        pdf.cell(48, 7, "Comments:", border=0)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 7, invoice.approval_comments)
    pdf.ln(2)

    pdf.section_title("PAYMENT DETAILS")
    pdf.two_col("Payment Date", _fmt_date(invoice.payment_date), "Payment Mode", invoice.payment_mode or "N/A")
    pdf.two_col("Transaction #", invoice.transaction_number or "N/A", "Paid By",
                payer.full_name if payer else "N/A")
    pdf.two_col("Paid Amount", _money(invoice.paid_amount), "Outstanding Balance", _money(invoice.remaining_balance))
    if invoice.accountant_comment:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*BRAND_GREY)
        pdf.cell(48, 7, "Accountant Note:", border=0)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 7, invoice.accountant_comment)
    pdf.ln(2)

    pdf.section_title("ATTACHMENTS & REFERENCES")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, f"Invoice Attachment: {os.path.basename(invoice.invoice_attachment_path) if invoice.invoice_attachment_path else 'N/A'}", ln=1)
    pdf.cell(0, 6, f"Payment Proof: {os.path.basename(invoice.payment_proof_path) if invoice.payment_proof_path else 'N/A'}", ln=1)
    pdf.ln(6)

    pdf.section_title("AUTHORIZATIONS & SIGNATURES")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*BRAND_BLUE)
    pdf.cell(63, 6, "Prepared By", border=0)
    pdf.cell(63, 6, "Approved By", border=0)
    pdf.cell(63, 6, "Paid By Accountant", border=0)
    pdf.ln(6)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(63, 6, (uploader.full_name or uploader.email) if uploader else "N/A", border=0)
    pdf.cell(63, 6, (approver.full_name or approver.email) if approver else "N/A", border=0)
    pdf.cell(63, 6, (payer.full_name or payer.email) if payer else "N/A", border=0)
    pdf.ln(22)
    pdf.set_draw_color(*BRAND_GREY)
    pdf.cell(63, 6, "_______________________", border=0)
    pdf.cell(63, 6, "_______________________", border=0)
    pdf.cell(63, 6, "_______________________", border=0)
    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*BRAND_GREY)
    pdf.cell(63, 5, "Signature & Date", border=0)
    pdf.cell(63, 5, "Signature & Date", border=0)
    pdf.cell(63, 5, "Signature & Date", border=0)

    fname = f"VOUCHER_{invoice.voucher_number}.pdf"
    out_path = os.path.join(save_dir, fname)
    pdf.output(out_path)
    return out_path
