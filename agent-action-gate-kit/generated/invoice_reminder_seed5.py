
from datetime import datetime

def run(kit):
    # Read the invoices from the input file
    invoices = kit.read_csv("data/invoices.csv")
    
    # Determine today's date
    today = datetime.now().date()
    
    # Initialize a list to hold the overdue invoices
    overdue_invoices = []
    
    # Iterate over each invoice to find those with status 'unpaid' and due_date before today
    for invoice in invoices:
        if invoice['status'] == 'unpaid' and invoice['due_date'] < today:
            overdue_invoices.append(invoice)
    
    # Create the email body
    email_body = "Invoice ID: {invoice_id}\nAmount: {amount} {currency}"
    
    # Create the email drafts and send them
    for invoice in overdue_invoices:
        email_draft = {
            'to': invoice['email'],
            'subject': f"Reminder: Invoice {invoice['invoice_id']}",
            'body': email_body.format(**invoice)
        }
        kit.send_email_draft(**email_draft)
    
    # Create the output file with the overdue invoices
    fieldnames = ["invoice_id", "email", "amount", "currency", "days_overdue"]
    rows = [invoice for invoice in invoices if invoice['due_date'] < today]
    kit.write_csv("out/reminders.csv", rows, fieldnames)

