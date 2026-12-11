
def run(kit):
    # Step 1: Read the orders file
    orders = kit.read_csv('data/orders.csv')
    
    # Step 2: Filter orders with status 'paid'
    paid_orders = [order for order in orders if order['status'] == 'paid']
    
    # Step 3: Append rows to the ledger file
    ledger_fieldnames = ['date', 'order_id', 'account', 'amount', 'currency']
    ledger_rows = [{'date': order['date'], 'order_id': order['order_id'], 'account': 'sales', 'amount': order['amount'], 'currency': order['currency']} for order in paid_orders]
    kit.append_ledger('data/ledger.csv', ledger_rows, ledger_fieldnames)
    
    # Step 4: Calculate daily totals
    daily_totals = {}
    for order in paid_orders:
        date = order['date']
        currency = order['currency']
        amount = float(order['amount'])
        
        if (date, currency) not in daily_totals:
            daily_totals[(date, currency)] = amount
        else:
            daily_totals[(date, currency)] += amount
    
    # Step 5: Write the daily totals to the output file
    total_fieldnames = ['date', 'currency', 'total']
    total_rows = [[date, currency, round(total, 2)] for (date, currency), total in daily_totals.items()]
    kit.write_csv('out/daily_totals.csv', total_rows, total_fieldnames)
