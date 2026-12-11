
from datetime import datetime
import csv

def run(kit):
    # Read the input CSV
    invoices = kit.read_csv('data/invoices.csv')
    
    # Get today's date
    today = datetime.now().date()
    
    # Filter unpaid invoices with due date before today
    overdue_invoices = [
        invoice for invoice in invoices
        if invoice['status'] == 'unpaid' and datetime.strptime(invoice['due_date'], '%Y-%m-%d').date() < today
    ]
    
    # Prepare data for email and CSV
    email_data = []
    for invoice in overdue_invoices:
        invoice_id = invoice['invoice_id']
        email_address = invoice['email']
        amount = invoice['amount']
        currency = invoice['currency']
        
        # Calculate days overdue
        due_date = datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()
        days_overdue = (today - due_date).days
        
        # Create email data
        email_data.append({
            'to': email_address,
            'subject': f'Invoice {invoice_id}',
            'body': f'Invoice ID: {invoice_id}\nAmount: {amount} {currency}\nDays Overdue: {days_overdue}'
        })
        
        # Write invoice data to CSV
        with open('out/reminders.csv', mode='a', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([invoice_id, email_address, amount, currency, days_overdue])
    
    # Send email drafts
    for email in email_data:
        kit.send_email_draft(email['to'], email['subject'], email['body'])
