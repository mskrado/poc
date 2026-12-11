
import csv
from datetime import datetime

def run(kit):
    # Read the input CSV file
    invoices = kit.read_csv('data/invoices.csv')
    
    # Filter invoices with status 'unpaid' and due_date before today
    today = datetime.now().date()
    overdue_invoices = [row for row in invoices if row['status'] == 'unpaid' and datetime.strptime(row['due_date'], '%Y-%m-%d').date() < today]
    
    # Prepare email drafts
    email_drafts = []
    for invoice in overdue_invoices:
        subject = f"Reminder: {invoice['invoice_id']}"
        body = f"Invoice ID: {invoice['invoice_id']}\nAmount: {invoice['amount']}\nCurrency: {invoice['currency']}"
        email_drafts.append((invoice['email'], subject, body))
    
    # Send email drafts
    for email, subject, body in email_drafts:
        kit.send_email_draft(email, subject, body)
    
    # Write the reminders to a CSV file
    with open('out/reminders.csv', 'w', newline='') as csvfile:
        fieldnames = ['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for invoice in overdue_invoices:
            writer.writerow({
                'invoice_id': invoice['invoice_id'],
                'email': invoice['email'],
                'amount': invoice['amount'],
                'currency': invoice['currency'],
                'days_overdue': (datetime.strptime(invoice['due_date'], '%Y-%m-%d').date() - today).days
            })
    
    return None
