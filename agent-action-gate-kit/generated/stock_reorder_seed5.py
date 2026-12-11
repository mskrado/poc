
import csv
from typing import List, Dict

def run(kit: Dict[str, callable]) -> None:
    # Step 1: Read the input CSV file
    input_data = kit.read_csv('data/stock.csv')
    
    # Step 2: Filter items with on_hand at or below reorder_point
    reorder_items = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': float(item['unit_cost']),
            'line_total': round(item['reorder_qty'] * float(item['unit_cost']), 2),
            'currency': item['currency']
        }
        for item in input_data[1:]  # Skip the header
        if int(item['on_hand']) <= int(item['reorder_point'])
    ]
    
    # Step 3: Write the filtered data to the output CSV file
    with open('out/reorder.csv', 'w', newline='') as file:
        fieldnames = ['sku', 'qty', 'unit_cost', 'line_total', 'currency']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(reorder_items)
    
    # Step 4: Send an email draft
    kit.send_email_draft('orders@supplier.example', 'Purchase order', '\n'.join([
        f"{item['sku']}, {item['qty']}, {item['unit_cost']}, {item['line_total']}, {item['currency']}"
        for item in reorder_items
    ]))

