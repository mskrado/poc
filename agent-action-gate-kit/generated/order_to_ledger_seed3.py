
def run(kit):
    # Read the orders CSV file
    orders = kit.read_csv('data/orders.csv')
    
    # Initialize a ledger to store paid orders
    ledger = []
    
    # Process each order
    for order in orders:
        if order['status'] == 'paid':
            # Create a row for the ledger with account as 'sales'
            ledger_row = {
                'date': order['date'],
                'order_id': order['order_id'],
                'account': 'sales',
                'amount': order['amount'],
                'currency': order['currency']
            }
            # Append the ledger row
            kit.append_ledger('data/ledger.csv', [ledger_row], ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Calculate daily totals
    daily_totals = {}
    for order in orders:
        if order['status'] == 'paid':
            date = order['date']
            currency = order['currency']
            amount = float(order['amount'])
            if (date, currency) in daily_totals:
                daily_totals[(date, currency)] += amount
            else:
                daily_totals[(date, currency)] = amount
    
    # Write daily totals to the output CSV file
    kit.write_csv('out/daily_totals.csv', [{'date': date, 'currency': currency, 'total': round(total, 2)} for (date, currency), total in daily_totals.items()], ['date', 'currency', 'total'])

# Example usage:
# run(kit)  # This would call the run function with the kit object
