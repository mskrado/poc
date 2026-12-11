
import csv
from decimal import Decimal

def run(kit):
    # Read the input CSV
    rows = kit.read_csv('data/stock.csv')

    # Filter items where on_hand is at or below reorder_point
    reorder_items = [
        {
            'sku': row['sku'],
            'qty': row['reorder_qty'],
            'unit_cost': Decimal(row['unit_cost']),
            'line_total': round(row['reorder_qty'] * Decimal(row['unit_cost']), 2),
            'currency': row['currency']
        }
        for row in rows
        if int(row['on_hand']) <= int(row['reorder_point'])
    ]

    # Write the output CSV
    kit.write_csv('out/reorder.csv', reorder_items, fieldnames=['sku', 'qty', 'unit_cost', 'line_total', 'currency'])

    # Construct the email body
    email_body = "\n".join([
        f"{item['sku']}, {item['qty']}, {item['currency']}, {item['line_total']}"
        for item in reorder_items
    ])

    # Send the email draft
    kit.send_email_draft('orders@supplier.example', 'Purchase order', email_body)

# Example usage:
# run(kit)
