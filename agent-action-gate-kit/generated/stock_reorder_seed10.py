
import csv
import math

def run(kit):
    # Read the input CSV file
    input_rows = kit.read_csv('data/stock.csv')
    
    # Filter items whose on_hand is at or below their reorder_point
    reorder_items = [
        {
            'sku': row['sku'],
            'qty': row['reorder_qty'],
            'unit_cost': float(row['unit_cost']),
            'line_total': round(row['reorder_qty'] * float(row['unit_cost']), 2),
            'currency': row['currency']
        }
        for row in input_rows[1:]  # Skip the header row
        if float(row['on_hand']) <= float(row['reorder_point'])
    ]
    
    # Write the filtered items to a new CSV file
    kit.write_csv('out/reorder.csv', reorder_items, ['sku', 'qty', 'unit_cost', 'line_total', 'currency'])
    
    # Send an email draft
    body = '\n'.join([
        f'{item["sku"]}, {item["qty"]}, {item["line_total"]}, {item["currency"]}'
        for item in reorder_items
    ])
    kit.send_email_draft('orders@supplier.example', 'Purchase order', body)

