
from datetime import datetime
from csv import DictReader, DictWriter

def run(kit):
    # Step 1: Read the input CSV
    input_path = 'data/invoices.csv'
    with open(input_path, mode='r', newline='') as file:
        invoices = list(DictReader(file))
    
    # Step 2: Get today's date
    today = datetime.now().date()
    
    # Step 3: Filter invoices with status 'unpaid' and due_date before today
    overdue_invoices = [invoice for invoice in invoices if invoice['status'] == 'unpaid' and datetime.strptime(invoice['due_date'], '%Y-%m-%d').date() < today]
    
    # Step 4: Prepare data for the email drafts
    drafts = []
    for invoice in overdue_invoices:
        email = invoice['email']
        amount = invoice['amount']
        currency = invoice['currency']
        days_overdue = (today - datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()).days
        drafts.append((invoice['invoice_id'], email, amount, currency, days_overdue))
    
    # Step 5: Send email drafts
    for draft in drafts:
        invoice_id, email, amount, currency, days_overdue = draft
        subject = f"Invoice Reminder: {invoice_id}"
        body = f"Dear {email},\n\nYour invoice {invoice_id} is for ${amount} {currency} and is overdue by {days_overdue} days.\n\nBest regards,\n[Your Name]"
        kit.send_email_draft(email, subject, body)
    
    # Step 6: Write the reminders.csv file
    output_path = 'out/reminders.csv'
    fieldnames = ['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
    with open(output_path, mode='w', newline='') as file:
        writer = DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(drafts)

    return None
