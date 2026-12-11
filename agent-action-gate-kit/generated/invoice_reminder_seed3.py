
from datetime import datetime

def run(kit):
    # Load invoices
    invoices = kit.read_csv('data/invoices.csv')
    
    # Get today's date
    today = datetime.now().date()
    
    # Filter unpaid invoices due before today
    overdue_invoices = [
        {
            'invoice_id': invoice['invoice_id'],
            'email': invoice['email'],
            'amount': invoice['amount'],
            'currency': invoice['currency'],
            'due_date': datetime.strptime(invoice['due_date'], '%Y-%m-%d').date(),
            'days_overdue': (today - invoice['due_date']).days
        }
        for invoice in invoices
        if invoice['status'] == 'unpaid' and invoice['due_date'] < today
    ]
    
    # Prepare data for the output CSV
    fieldnames = ['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
    rows = [
        {
            'invoice_id': invoice['invoice_id'],
            'email': invoice['email'],
            'amount': invoice['amount'],
            'currency': invoice['currency'],
            'days_overdue': invoice['days_overdue']
        }
        for invoice in overdue_invoices
    ]
    
    # Send email drafts
    for invoice in overdue_invoices:
        kit.send_email_draft(
            invoice['email'],
            f"Reminder for {invoice['invoice_id']}",
            f"Amount: {invoice['amount']} {invoice['currency']}\nDays Overdue: {invoice['days_overdue']}"
        )
    
    # Write the output CSV
    kit.write_csv('out/reminders.csv', rows, fieldnames)

