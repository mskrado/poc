
import datetime
from kit import read_csv, write_csv

def run(kit):
    # Read the input CSV file
    invoices = read_csv('data/invoices.csv')
    
    # Get the current date
    today = datetime.date.today()
    
    # Filter invoices with status 'unpaid' and due_date before today
    overdue_invoices = [
        invoice for invoice in invoices
        if invoice['status'] == 'unpaid' and invoice['due_date'] < today
    ]
    
    # Send email drafts to each overdue invoice
    for invoice in overdue_invoices:
        email_subject = f"Reminder: Invoice {invoice['invoice_id']}"
        email_body = f"Amount: {invoice['amount']} {invoice['currency']}"
        kit.send_email_draft(invoice['email'], email_subject, email_body)
    
    # Calculate the number of days overdue for each invoice
    for invoice in overdue_invoices:
        days_overdue = (today - datetime.datetime.strptime(invoice['due_date'], '%Y-%m-%d')).days
        invoice['days_overdue'] = days_overdue
    
    # Write the filtered and updated invoices to the output CSV file
    fieldnames = ['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
    write_csv('out/reminders.csv', overdue_invoices, fieldnames)

