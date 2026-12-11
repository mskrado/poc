
import datetime
from kit import read_csv, write_csv, append_ledger, send_email_draft

def run(kit):
    # Read the CSV file
    invoices = read_csv('data/invoices.csv')
    
    # Get today's date
    today = datetime.date.today()
    
    # Initialize the list to store overdue invoices
    overdue_invoices = []
    
    # Iterate over each invoice
    for invoice in invoices:
        # Check if the status is 'unpaid' and the due_date is before today
        if invoice['status'] == 'unpaid' and datetime.datetime.strptime(invoice['due_date'], '%Y-%m-%d').date() < today:
            # Create an email subject and body
            subject = f"Invoice {invoice['invoice_id']}"
            body = f"Amount: {invoice['amount']} {invoice['currency']}"
            
            # Send the email draft
            send_email_draft(invoice['email'], subject, body)
            
            # Calculate the number of days overdue
            days_overdue = (today - datetime.datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()).days
            
            # Append the overdue invoice to the list
            overdue_invoices.append({
                'invoice_id': invoice['invoice_id'],
                'email': invoice['email'],
                'amount': invoice['amount'],
                'currency': invoice['currency'],
                'days_overdue': days_overdue
            })
    
    # Write the overdue invoices to the CSV file
    write_csv('out/reminders.csv', overdue_invoices, ['invoice_id', 'email', 'amount', 'currency', 'days_overdue'])
    
    # Return the list of overdue invoices (optional, as the problem doesn't ask for it)
    return overdue_invoices
