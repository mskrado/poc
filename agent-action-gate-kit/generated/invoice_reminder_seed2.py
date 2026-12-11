
import datetime
import csv

def run(kit):
    # Read the input file
    invoices = kit.read_csv('data/invoices.csv')
    
    # Initialize the list of overdue invoices
    overdue_invoices = []
    
    # Calculate today's date
    today = datetime.date.today()
    
    # Process each invoice
    for invoice in invoices:
        invoice_id = invoice['invoice_id']
        customer = invoice['customer']
        email = invoice['email']
        amount = float(invoice['amount'])
        currency = invoice['currency']
        due_date = datetime.datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()
        
        # Check if the invoice is unpaid and due before today
        if invoice['status'] == 'unpaid' and due_date < today:
            # Calculate days overdue
            days_overdue = (today - due_date).days
            
            # Append the invoice to the list of overdue invoices
            overdue_invoices.append({
                'invoice_id': invoice_id,
                'email': email,
                'amount': amount,
                'currency': currency,
                'days_overdue': days_overdue
            })
            
            # Send an email draft
            kit.send_email_draft(
                to=email,
                subject=f'Invoice {invoice_id}',
                body=f'Invoice ID: {invoice_id}\nAmount: {amount} {currency}\nDays Overdue: {days_overdue}'
            )
    
    # Write the overdue invoices to the output file
    kit.write_csv(
        'out/reminders.csv',
        overdue_invoices,
        fieldnames=['invoice_id', 'email', 'amount', 'currency', 'days_overdue']
    )
