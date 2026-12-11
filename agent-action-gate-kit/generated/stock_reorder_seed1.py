
import csv

def run(kit):
    # Step 1: Read the input CSV file
    stock_data = kit.read_csv('data/stock.csv')
    
    # Step 2: Filter items with on_hand <= reorder_point
    reorder_items = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': item['unit_cost'],
            'line_total': round(float(item['unit_cost']) * float(item['reorder_qty']), 2),
            'currency': item['currency']
        }
        for item in stock_data[1:]  # Skip the header row
        if float(item['on_hand']) <= float(item['reorder_point'])
    ]
    
    # Step 3: Write the filtered items to the output CSV file
    kit.write_csv('out/reorder.csv', reorder_items, ['sku', 'qty', 'unit_cost', 'line_total', 'currency'])
    
    # Step 4: Prepare the email body
    email_body = "\n".join([
        f"{item['sku']}, {item['qty']}, {item['currency']} {item['line_total']}"
        for item in reorder_items
    ])
    
    # Step 5: Send the email draft
    kit.send_email_draft('orders@supplier.example', 'Purchase order', email_body)
    
    # Return None as per the requirement
    return None
