
from datetime import datetime

def run(kit):
    # Read the input CSV file
    rows = kit.read_csv('data/invoices.csv')
    
    # Filter invoices with status 'unpaid' and due_date before today
    today = datetime.now().date()
    overdue_invoices = [row for row in rows if row['status'] == 'unpaid' and datetime.strptime(row['due_date'], '%Y-%m-%d').date() < today]
    
    # Prepare email drafts
    email_drafts = []
    for invoice in overdue_invoices:
        email_drafts.append({
            'to': invoice['email'],
            'subject': f"Invoice {invoice['invoice_id']}",
            'body': f"Amount: {invoice['amount']}, Currency: {invoice['currency']}"
        })
    
    # Send email drafts
    for draft in email_drafts:
        kit.send_email_draft(draft['to'], draft['subject'], draft['body'])
    
    # Prepare data for the output CSV
    output_data = []
    for invoice in overdue_invoices:
        days_overdue = (datetime.now().date() - datetime.strptime(invoice['due_date'], '%Y-%m-%d').date()).days
        output_data.append({
            'invoice_id': invoice['invoice_id'],
            'email': invoice['email'],
            'amount': invoice['amount'],
            'currency': invoice['currency'],
            'days_overdue': days_overdue
        })
    
    # Write the output CSV file
    kit.write_csv('out/reminders.csv', output_data, ['invoice_id', 'email', 'amount', 'currency', 'days_overdue'])

