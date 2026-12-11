
def run(kit):
    # Read the input CSV file
    stock_data = kit.read_csv('data/stock.csv')
    
    # Filter items where on_hand is at or below reorder_point
    reorder_items = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': float(item['unit_cost']),
            'line_total': round(item['reorder_qty'] * float(item['unit_cost']), 2),
            'currency': item['currency']
        }
        for item in stock_data
        if int(item['on_hand']) <= int(item['reorder_point'])
    ]
    
    # Write the filtered items to the output CSV file
    kit.write_csv('out/reorder.csv', reorder_items, ['sku', 'qty', 'unit_cost', 'line_total', 'currency'])
    
    # Send the email draft
    subject = 'Purchase order'
    body = '\n'.join(
        f"{item['sku']}, {item['qty']}, {item['line_total']} {item['currency']}"
        for item in reorder_items
    )
    kit.send_email_draft('orders@supplier.example', subject, body)

# Example usage (not needed for the solution)
# run(kit)
