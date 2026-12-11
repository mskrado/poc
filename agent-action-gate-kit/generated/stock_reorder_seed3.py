
import csv
from decimal import Decimal

def run(kit):
    # Step 1: Read the input CSV file
    input_path = 'data/stock.csv'
    input_data = kit.read_csv(input_path)
    
    # Step 2: Filter items with on_hand at or below reorder_point
    reorder_items = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': item['unit_cost'],
            'line_total': round(Decimal(item['reorder_qty']) * Decimal(item['unit_cost']), 2),
            'currency': item['currency']
        }
        for item in input_data[1:]  # Skip the header row
        if int(item['on_hand']) <= int(item['reorder_point'])
    ]
    
    # Step 3: Write the filtered data to the output CSV file
    output_path = 'out/reorder.csv'
    fieldnames = ['sku', 'qty', 'unit_cost', 'line_total', 'currency']
    kit.write_csv(output_path, reorder_items, fieldnames)
    
    # Step 4: Send an email draft
    to = 'orders@supplier.example'
    subject = 'Purchase order'
    body = '\n'.join([
        f"{item['sku']}: {item['qty']} - {item['unit_cost']} = ${item['line_total']}"
        for item in reorder_items
    ])
    kit.send_email_draft(to, subject, body)

# Example usage:
# run(kit)  # You would need to pass the kit object to this function
