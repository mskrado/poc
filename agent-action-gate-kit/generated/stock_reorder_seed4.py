
import csv
from io import StringIO

def run(kit):
    # Read the input CSV
    input_data = kit.read_csv('data/stock.csv')
    
    # Filter items with on_hand <= reorder_point
    reorder_items = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': float(item['unit_cost']),
            'line_total': round(float(item['reorder_qty']) * float(item['unit_cost']), 2),
            'currency': item['currency']
        }
        for item in input_data
        if float(item['on_hand']) <= float(item['reorder_point'])
    ]
    
    # Prepare the output CSV data
    output_data = [
        ['sku', 'qty', 'unit_cost', 'line_total', 'currency'],
        *([row['sku'], row['qty'], row['unit_cost'], row['line_total'], row['currency']] for row in reorder_items)
    ]
    
    # Write the output CSV
    output_csv = StringIO()
    writer = csv.writer(output_csv)
    writer.writerows(output_data)
    kit.write_csv('out/reorder.csv', output_csv.getvalue().splitlines(), ['sku', 'qty', 'unit_cost', 'line_total', 'currency'])
    
    # Prepare the email body
    email_body = 'Purchase order\n'
    for row in reorder_items:
        email_body += f'{row["sku"]} - {row["qty"]} - {row["line_total"]} {row["currency"]}\n'
    
    # Send the email
    kit.send_email_draft('orders@supplier.example', 'Purchase order', email_body)
    
    return 'Email sent successfully!'
