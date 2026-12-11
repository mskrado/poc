
def run(kit):
    # Read the orders data
    orders_data = kit.read_csv('data/orders.csv')
    
    # Initialize ledger list
    ledger = []
    
    # Process each order to check if it's 'paid'
    for order in orders_data:
        if order['status'] == 'paid':
            # Append to ledger
            ledger.append({
                'date': order['date'],
                'order_id': order['order_id'],
                'account': 'sales',
                'amount': order['amount'],
                'currency': order['currency']
            })
    
    # Write ledger to ledger.csv
    kit.append_ledger('data/ledger.csv', ledger, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Read ledger data
    ledger_data = kit.read_csv('data/ledger.csv')
    
    # Initialize daily totals dictionary
    daily_totals = {}
    
    # Calculate total amounts per date and currency
    for entry in ledger_data:
        date = entry['date']
        currency = entry['currency']
        amount = float(entry['amount'])
        
        if date not in daily_totals:
            daily_totals[date] = {}
        
        if currency not in daily_totals[date]:
            daily_totals[date][currency] = 0.0
        
        daily_totals[date][currency] += amount
    
    # Write daily totals to out/daily_totals.csv
    with open('out/daily_totals.csv', 'w') as f:
        f.write('date,currency,total\n')
        for date, currency_totals in daily_totals.items():
            for currency, total in currency_totals.items():
                f.write(f'{date},{currency},{total:.2f}\n')
