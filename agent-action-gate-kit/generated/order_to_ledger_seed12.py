
def run(kit):
    # Step 1: Read the input CSV file
    orders = kit.read_csv('data/orders.csv')
    
    # Step 2: Prepare rows for ledger
    ledger_rows = []
    for order in orders:
        if order['status'] == 'paid':
            ledger_rows.append({
                'date': order['date'],
                'order_id': order['order_id'],
                'account': 'sales',
                'amount': order['amount'],
                'currency': order['currency']
            })
    
    # Step 3: Append ledger rows to the ledger CSV file
    kit.append_ledger('data/ledger.csv', ledger_rows, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Step 4: Prepare rows for daily totals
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
    
    # Step 5: Write the daily totals CSV file
    kit.write_csv('out/daily_totals.csv', [
        {'date': date, 'currency': currency, 'total': round(total, 2)}
        for (date, currency), total in daily_totals.items()
    ], ['date', 'currency', 'total'])
