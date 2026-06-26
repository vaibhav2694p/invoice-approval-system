"""End-to-end InvoiceFlow workflow test."""
import requests, sys, hashlib
from datetime import datetime, timedelta

BASE = "http://localhost:8000"


def gen_password(email):
    h = hashlib.sha256(f"{email}-invoiceflow-secret-2024".encode()).hexdigest()[:12]
    return f"Sbg@{h[:8]}"


def must_ok(r, label):
    if not r.ok:
        print(f"FAIL {label}: {r.status_code} {r.text}")
        sys.exit(1)
    print(f"PASS {label}")
    return r.json()


def login(email):
    pw = gen_password(email)
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": pw})
    return must_ok(r, f"Login {email}")["access_token"]


def main():
    print("=" * 60)
    print("InvoiceFlow — Invoice Workflow E2E Test")
    print("=" * 60)

    up_tok = login("uploader@example.com")
    ap_tok = login("approver1@example.com")
    ac_tok = login("accountant@example.com")

    files = {"attachment": ("inv.pdf", b"%PDF-1.4 test", "application/pdf")}
    data = {
        "vendor_name": "Acme Corp", "vendor_email": "vendor@acme.test",
        "invoice_number": f"ACME-{datetime.now().strftime('%H%M%S')}",
        "invoice_date": datetime.now().isoformat(),
        "due_date": (datetime.now() + timedelta(days=30)).isoformat(),
        "amount": 50000.0, "gst_tax_percent": 18.0, "tds_percent": 2.0,
        "notes": "Q4 services rendered",
    }
    r = requests.post(f"{BASE}/invoices/upload", headers={"Authorization": f"Bearer {up_tok}"},
                      data=data, files=files)
    inv = must_ok(r, "Upload")
    assert inv["status"] == "Pending Approval"
    assert abs(inv["gst_tax_amount"] - 9000.0) < 0.01
    assert abs(inv["tds_amount"] - 1000.0) < 0.01

    r = requests.post(f"{BASE}/invoices/{inv['id']}/approve",
                      headers={"Authorization": f"Bearer {ap_tok}"},
                      json={"comment": "Verified and approved"})
    inv = must_ok(r, "Approve")
    assert inv["status"] == "Sent to Accountant"

    files2 = {"proof": ("p.pdf", b"%PDF", "application/pdf")}
    data2 = {
        "payment_date": datetime.now().isoformat(), "payment_mode": "NEFT",
        "transaction_number": "TXN99999", "paid_amount": 58000.0,
        "remaining_balance": 0.0, "accountant_comment": "Paid in full",
    }
    r = requests.post(f"{BASE}/invoices/{inv['id']}/pay",
                      headers={"Authorization": f"Bearer {ac_tok}"},
                      data=data2, files=files2)
    must_ok(r, "Payment")

    r = requests.get(f"{BASE}/invoices/{inv['id']}/voucher",
                     headers={"Authorization": f"Bearer {up_tok}"})
    if r.ok and r.content[:4] == b"%PDF":
        print(f"PASS Voucher PDF downloaded ({len(r.content)} bytes)")
    else:
        print("FAIL Voucher"); sys.exit(1)

    r = requests.get(f"{BASE}/invoices/{inv['id']}/history",
                     headers={"Authorization": f"Bearer {up_tok}"})
    logs = must_ok(r, "History")
    actions = [l["action"] for l in logs]
    print(f"   Actions: {actions}")
    assert "Upload" in actions and "Approve" in actions and "Process Payment" in actions
    assert any("Email Sent to Approver" in a for a in actions)
    assert any("Email Sent to Accountant" in a for a in actions)

    files3 = {"attachment": ("bad.pdf", b"%PDF", "application/pdf")}
    data3 = {**data, "invoice_number": f"BAD-{datetime.now().strftime('%H%M%S')}",
             "vendor_name": "Suspicious Vendor"}
    r = requests.post(f"{BASE}/invoices/upload",
                      headers={"Authorization": f"Bearer {up_tok}"},
                      data=data3, files=files3)
    inv2 = must_ok(r, "Upload bad")
    r = requests.post(f"{BASE}/invoices/{inv2['id']}/reject",
                      headers={"Authorization": f"Bearer {ap_tok}"},
                      json={"comment": "Vendor not in approved list"})
    inv2 = must_ok(r, "Reject")
    assert inv2["status"] == "Rejected"
    assert inv2["rejection_reason"] == "Vendor not in approved list"

    print("=" * 60)
    print("ALL TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
