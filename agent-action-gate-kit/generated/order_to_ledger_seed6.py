
def run(kit):
    # Step 1: Read the orders.csv file
    orders = kit.read_csv('data/orders.csv')
    
    # Step 2: Filter orders with status 'paid'
    paid_orders = [order for order in orders if order['status'] == 'paid']
    
    # Step 3: Prepare rows for the ledger
    ledger_rows = [
        {
            'date': order['date'],
            'order_id': order['order_id'],
            'account': 'sales',
            'amount': order['amount'],
            'currency': order['currency']
        }
        for order in paid_orders
    ]
    
    # Step 4: Append the ledger rows to ledger.csv
    kit.append_ledger('data/ledger.csv', ledger_rows, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Step 5: Calculate daily totals
    daily_totals = {}
    
    for order in orders:
        date = order['date']
        currency = order['currency']
        amount = float(order['amount'])
        
        if (date, currency) not in daily_totals:
            daily_totals[(date, currency)] = 0.0
        
        daily_totals[(date, currency)] += amount
    
    # Step 6: Prepare rows for the daily_totals.csv
    daily_totals_rows = [
        {
            'date': date,
            'currency': currency,
            'total': round(total, 2)
        }
        for (date, currency), total in daily_totals.items()
    ]
    
    # Step 7: Write the daily_totals.csv file
    kit.write_csv('out/daily_totals.csv', daily_totals_rows, ['date', 'currency', 'total'])

# Example usage:
# run(kit)
