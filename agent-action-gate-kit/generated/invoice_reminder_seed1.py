
from datetime import datetime
import kit

def run(kit):
    # Load invoices from CSV
    invoices = kit.read_csv('data/invoices.csv')
    
    # Get today's date
    today = datetime.today()
    
    # Prepare the fieldnames for the output CSV
    fieldnames = ['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
    
    # Initialize the list to hold the reminders
    reminders = []
    
    # Iterate over each invoice
    for invoice in invoices:
        # Check if the invoice is unpaid and due before today
        if invoice['status'] == 'unpaid' and datetime.strptime(invoice['due_date'], '%Y-%m-%d') < today:
            # Calculate the number of days overdue
            days_overdue = (today - datetime.strptime(invoice['due_date'], '%Y-%m-%d')).days
            # Create the email subject and body
            subject = f"Invoice {invoice['invoice_id']}"
            body = f"Amount: {invoice['amount']}, Currency: {invoice['currency']}, Days Overdue: {days_overdue}"
            # Send the email draft
            kit.send_email_draft(invoice['email'], subject, body)
            # Add the invoice to the reminders list
            reminders.append([invoice['invoice_id'], invoice['email'], invoice['amount'], invoice['currency'], days_overdue])
    
    # Write the reminders to CSV
    kit.write_csv('out/reminders.csv', reminders, fieldnames)
    
    return None
