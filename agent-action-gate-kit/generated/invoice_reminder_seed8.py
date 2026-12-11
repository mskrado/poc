
from datetime import datetime

def run(kit):
    # Read the invoices from the input CSV file
    invoices = kit.read_csv('data/invoices.csv')
    
    # Calculate today's date
    today = datetime.now().date()
    
    # Initialize a list to hold the reminders
    reminders = []
    
    # Iterate over each invoice
    for invoice in invoices:
        # Check if the invoice is unpaid and the due date is before today
        if invoice['status'] == 'unpaid' and invoice['due_date'] < today:
            # Calculate the number of days overdue
            days_overdue = (today - datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()).days
            # Create a dictionary for the reminder
            reminder = {
                'invoice_id': invoice['invoice_id'],
                'email': invoice['email'],
                'amount': invoice['amount'],
                'currency': invoice['currency'],
                'days_overdue': days_overdue
            }
            # Append the reminder to the list
            reminders.append(reminder)
            # Send an email draft to the invoice's email address
            kit.send_email_draft(
                to=invoice['email'],
                subject=f'Reminder: {invoice["invoice_id"]}',
                body=f'Invoice {invoice["invoice_id"]} is unpaid and due on {invoice["due_date"]}. Amount: {invoice["amount"]} {invoice["currency"]}'
            )
    
    # Write the reminders to the output CSV file
    kit.write_csv('out/reminders.csv', reminders, ['invoice_id', 'email', 'amount', 'currency', 'days_overdue'])

