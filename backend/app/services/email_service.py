import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
from dotenv import load_dotenv
from typing import Optional
import base64
import json

load_dotenv()

class EmailService:
    def __init__(self):
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.sender_email = os.getenv("SENDER_EMAIL")
        self.sender_password = os.getenv("SENDER_PASSWORD")
        self.company_name = os.getenv("COMPANY_NAME", "Your Company")
        self.company_email = os.getenv("COMPANY_EMAIL", "noreply@yourcompany.com")
    
    def send_email(self, to_email: str, subject: str, body: str, attachments: Optional[list] = None):
        message = MIMEMultipart()
        message["From"] = f"{self.company_name} <{self.sender_email}>"
        message["To"] = to_email
        message["Subject"] = subject
        
        message.attach(MIMEText(body, "plain"))
        
        if attachments:
            for attachment in attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(open(attachment, "rb").read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename= {os.path.basename(attachment)}",
                )
                message.attach(part)
        
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.send_message(message)
            server.quit()
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def send_invoice_for_approval(self, invoice_id: int, uploader_id: int):
        # This would fetch invoice and uploader details from database
        # For now, using placeholder data
        to_email = "director@yourcompany.com"
        subject = f"New Invoice Requires Approval - Invoice #{invoice_id}"
        
        body = f"""
        Dear Director,
        
        A new invoice has been uploaded and requires your approval.
        
        Invoice Details:
        - Invoice ID: {invoice_id}
        - Vendor: [Vendor Name]
        - Amount: [Amount]
        - Due Date: [Due Date]
        
        Please log in to the system to review and approve or reject this invoice.
        
        Regards,
        {self.company_name}
        """
        
        return self.send_email(to_email, subject, body)
    
    def send_invoice_to_accountant(self, invoice_id: int, director_id: int):
        to_email = "accountant@yourcompany.com"
        subject = f"Invoice Approved - Ready for Payment Processing - Invoice #{invoice_id}"
        
        body = f"""
        Dear Accountant,
        
        The invoice #{invoice_id} has been approved by the Director and is now ready for payment processing.
        
        Invoice Details:
        - Invoice ID: {invoice_id}
        - Vendor: [Vendor Name]
        - Amount: [Amount]
        
        Please log in to the system to process the payment.
        
        Regards,
        {self.company_name}
        """
        
        return self.send_email(to_email, subject, body)
    
    def send_rejection_notification(self, invoice_id: int, director_id: int, comments: str):
        # Fetch uploader email from database
        to_email = "uploader@yourcompany.com"
        subject = f"Invoice Rejected - Invoice #{invoice_id}"
        
        body = f"""
        Dear Uploader,
        
        Your invoice #{invoice_id} has been rejected by the Director.
        
        Rejection Reason:
        {comments}
        
        Please log in to the system to view details and make necessary changes.
        
        Regards,
        {self.company_name}
        """
        
        return self.send_email(to_email, subject, body)
    
    def send_payment_confirmation(self, invoice_id: int, accountant_id: int):
        to_email = "uploader@yourcompany.com"
        subject = f"Payment Completed - Invoice #{invoice_id}"
        
        body = f"""
        Dear Uploader,
        
        Your invoice #{invoice_id} has been paid successfully.
        
        Payment Details:
        - Invoice ID: {invoice_id}
        - Payment Date: [Payment Date]
        - Paid Amount: [Amount]
        
        A payment voucher has been generated and is available for download.
        
        Regards,
        {self.company_name}
        """
        
        return self.send_email(to_email, subject, body)