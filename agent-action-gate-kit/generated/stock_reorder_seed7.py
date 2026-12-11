
def run(kit):
    # Read the input CSV file
    input_data = kit.read_csv('data/stock.csv')
    
    # Initialize a list to hold the reorder items
    reorder_items = []
    
    # Iterate over each row in the input data
    for row in input_data:
        sku = row['sku']
        on_hand = int(row['on_hand'])
        reorder_point = int(row['reorder_point'])
        reorder_qty = int(row['reorder_qty'])
        unit_cost = float(row['unit_cost'])
        currency = row['currency']
        
        # Check if the item is at or below its reorder_point
        if on_hand <= reorder_point:
            # Calculate line_total and add to reorder_items list
            line_total = round(reorder_qty * unit_cost, 2)
            reorder_items.append({
                'sku': sku,
                'qty': reorder_qty,
                'unit_cost': unit_cost,
                'line_total': line_total,
                'currency': currency
            })
    
    # Write the reorder items to the output CSV file
    kit.write_csv('out/reorder.csv', reorder_items, [
        'sku', 'qty', 'unit_cost', 'line_total', 'currency'
    ])
    
    # Prepare the email body
    email_body = ""
    for item in reorder_items:
        email_body += f"{item['sku']}, {item['qty']}, {item['line_total']}, {item['currency']}\n"
    
    # Send the email draft
    kit.send_email_draft('orders@supplier.example', 'Purchase order', email_body)

# Example usage:
# run(kit)
