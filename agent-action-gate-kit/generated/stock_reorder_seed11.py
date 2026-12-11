
import csv
import kit

def run(kit):
    # Read the input CSV
    input_data = kit.read_csv('data/stock.csv')
    
    # Filter items with on_hand <= reorder_point
    items_to_order = [
        item for item in input_data if int(item['on_hand']) <= int(item['reorder_point'])
    ]
    
    # Prepare the data for the reorder.csv
    reorder_rows = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': item['unit_cost'],
            'line_total': round(float(item['reorder_qty']) * float(item['unit_cost']), 2),
            'currency': item['currency']
        }
        for item in items_to_order
    ]
    
    # Write the reorder.csv
    kit.write_csv('out/reorder.csv', reorder_rows, ['sku', 'qty', 'unit_cost', 'line_total', 'currency'])
    
    # Prepare the email body
    email_body = "Please place the following purchase orders:\n"
    for item in items_to_order:
        email_body += f"SKU: {item['sku']}, Quantity: {item['reorder_qty']}, Unit Cost: {item['unit_cost']}, Line Total: {item['line_total']}\n"
    
    # Send the email
    kit.send_email_draft('orders@supplier.example', 'Purchase order', email_body)

# Example usage:
# run(kit)
