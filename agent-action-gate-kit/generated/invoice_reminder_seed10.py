
from datetime import datetime

def run(kit):
    # Read the input CSV file
    invoices = kit.read_csv('data/invoices.csv')
    
    # Get today's date
    today = datetime.now().date()
    
    # Find unpaid invoices with due date before today
    overdue_invoices = []
    for invoice in invoices:
        if invoice['status'] == 'unpaid' and datetime.strptime(invoice['due_date'], '%Y-%m-%d').date() < today:
            overdue_invoices.append(invoice)
    
    # Send email drafts for each overdue invoice
    for invoice in overdue_invoices:
        kit.send_email_draft(
            to=invoice['email'],
            subject=f'Invoice {invoice["invoice_id"]} - Amount: {invoice["amount"]} {invoice["currency"]}',
            body=f'Due Date: {invoice["due_date"]}'
        )
    
    # Calculate days overdue
    for invoice in overdue_invoices:
        days_overdue = (today - datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()).days
        invoice['days_overdue'] = days_overdue
    
    # Write the reminders CSV file
    headers = ['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
    kit.write_csv('out/reminders.csv', overdue_invoices, headers)
