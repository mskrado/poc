
import csv

def run(kit):
    # Read the input CSV
    input_data = kit.read_csv('data/stock.csv')
    
    # Filter items with on_hand at or below reorder_point
    reorder_items = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': float(item['unit_cost']),
            'line_total': round(float(item['reorder_qty']) * float(item['unit_cost'], 2),
            'currency': item['currency']
        }
        for item in input_data
        if float(item['on_hand']) <= float(item['reorder_point'])
    ]
    
    # Write the filtered data to out/reorder.csv
    with open('out/reorder.csv', 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['sku', 'qty', 'unit_cost', 'line_total', 'currency'])
        writer.writeheader()
        writer.writerows(reorder_items)
    
    # Create the email body
    email_body = ''
    for item in reorder_items:
        email_body += f"SKU: {item['sku']}, Qty: {item['qty']}, Unit Cost: {item['unit_cost']}, Line Total: {item['line_total']}, Currency: {item['currency']}\n"
    
    # Send the email draft
    kit.send_email_draft(
        to="orders@supplier.example",
        subject="Purchase order",
        body=email_body
    )

