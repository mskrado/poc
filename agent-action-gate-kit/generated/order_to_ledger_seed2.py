
def run(kit):
    # Step 1: Read the orders from the CSV file
    orders = kit.read_csv('data/orders.csv')
    
    # Step 2: Filter orders to get only the paid ones
    paid_orders = [order for order in orders if order['status'] == 'paid']
    
    # Step 3: Prepare data for the ledger file
    ledger_data = []
    for order in paid_orders:
        ledger_data.append({
            'date': order['date'],
            'order_id': order['order_id'],
            'account': 'sales',
            'amount': order['amount'],
            'currency': order['currency']
        })
    
    # Step 4: Append the ledger data to the ledger file
    kit.append_ledger('data/ledger.csv', ledger_data, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Step 5: Prepare data for the daily_totals file
    daily_totals = {}
    for order in paid_orders:
        currency = order['currency']
        if currency not in daily_totals:
            daily_totals[currency] = {'date': order['date'], 'total': 0}
        daily_totals[currency]['total'] += float(order['amount'])
    
    # Step 6: Round the total amounts to 2 decimals and write to the daily_totals file
    with open('out/daily_totals.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['date', 'currency', 'total'])
        for currency, data in daily_totals.items():
            writer.writerow([data['date'], currency, round(data['total'], 2)])
