
def run(kit):
    # Read the orders from the input file
    orders = kit.read_csv('data/orders.csv')

    # Prepare the ledger rows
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

    # Append the ledger rows to the ledger file
    kit.append_ledger('data/ledger.csv', ledger_rows, ['date', 'order_id', 'account', 'amount', 'currency'])

    # Prepare the daily totals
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

    # Write the daily totals to the output file
    kit.write_csv('out/daily_totals.csv', [{'date': date, 'currency': currency, 'total': round(amount, 2)} for (date, currency), amount in daily_totals.items()], ['date', 'currency', 'total'])
