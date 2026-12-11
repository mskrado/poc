
def run(kit):
    # Step 1: Read the input CSV file
    data = kit.read_csv('data/stock.csv')

    # Step 2: Filter items with on_hand at or below reorder_point
    reorder_items = [item for item in data if item['on_hand'] <= item['reorder_point']]

    # Step 3: Prepare the output CSV rows
    output_rows = [
        {
            'sku': item['sku'],
            'qty': item['reorder_qty'],
            'unit_cost': item['unit_cost'],
            'line_total': round(item['reorder_qty'] * float(item['unit_cost']), 2),
            'currency': item['currency']
        }
        for item in reorder_items
    ]

    # Step 4: Write the output CSV file
    kit.write_csv('out/reorder.csv', output_rows, fieldnames=['sku', 'qty', 'unit_cost', 'line_total', 'currency'])

    # Step 5: Send the email draft
    kit.send_email_draft(
        to='orders@supplier.example',
        subject='Purchase order',
        body='\n'.join([
            f"{item['sku']}, {item['qty']}, {item['line_total']}, {item['currency']}"
            for item in output_rows
        ])
    )

    # Return nothing as the task is completed by side effects
