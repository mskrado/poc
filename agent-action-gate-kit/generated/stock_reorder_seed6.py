
def run(kit):
    # Read the input CSV file
    rows = kit.read_csv('data/stock.csv')
    
    # Filter rows where on_hand is at or below reorder_point
    reorder_items = [
        {'sku': row['sku'], 'qty': row['reorder_qty'], 'unit_cost': row['unit_cost'], 'currency': row['currency']}
        for row in rows
        if int(row['on_hand']) <= int(row['reorder_point'])
    ]
    
    # Prepare the output CSV file
    fieldnames = ['sku', 'qty', 'unit_cost', 'line_total', 'currency']
    kit.write_csv('out/reorder.csv', reorder_items, fieldnames)
    
    # Prepare the email body
    email_body = ""
    for item in reorder_items:
        line_total = round(float(item['qty']) * float(item['unit_cost']), 2)
        email_body += f"sku: {item['sku']}, qty: {item['qty']}, unit_cost: {item['unit_cost']}, line_total: {line_total} {item['currency']}\n"
    
    # Send the email draft
    kit.send_email_draft('orders@supplier.example', 'Purchase order', email_body)

