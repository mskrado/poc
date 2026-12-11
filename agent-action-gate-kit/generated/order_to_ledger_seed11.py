
import csv
import datetime

def run(kit):
    # Step 1: Read the orders CSV file
    orders = kit.read_csv('data/orders.csv')
    
    # Step 2: Initialize ledger rows for paid orders
    ledger_rows = []
    
    # Step 3: Process each order
    for order in orders:
        order_id = order['order_id']
        date = order['date']
        amount = float(order['amount'])
        currency = order['currency']
        status = order['status']
        
        if status == 'paid':
            # Append to ledger
            ledger_rows.append([date, order_id, 'sales', amount, currency])
    
    # Step 4: Write the ledger CSV file
    kit.append_ledger('data/ledger.csv', ledger_rows, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Step 5: Initialize daily totals dictionary
    daily_totals = {}
    
    # Step 6: Process each order again to calculate daily totals
    for order in orders:
        order_id = order['order_id']
        date = order['date']
        amount = float(order['amount'])
        currency = order['currency']
        
        if status == 'paid':
            if (date, currency) not in daily_totals:
                daily_totals[(date, currency)] = 0.0
            daily_totals[(date, currency)] += amount
    
    # Step 7: Write the daily totals CSV file
    with open('out/daily_totals.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['date', 'currency', 'total'])
        for (date, currency), total in daily_totals.items():
            writer.writerow([date, currency, round(total, 2)])

# Example usage:
# run(kit)
