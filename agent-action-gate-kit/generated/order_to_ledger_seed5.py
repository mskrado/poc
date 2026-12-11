
from typing import List, Dict
import csv

def run(kit: Dict[str, callable]) -> None:
    # Step 1: Read the orders CSV file
    orders = kit.read_csv('data/orders.csv')
    
    # Step 2: Filter orders with status 'paid'
    paid_orders = [order for order in orders if order['status'] == 'paid']
    
    # Step 3: Prepare rows for the ledger
    ledger_rows = []
    for order in paid_orders:
        ledger_row = {
            'date': order['date'],
            'order_id': order['order_id'],
            'account': 'sales',
            'amount': order['amount'],
            'currency': order['currency']
        }
        ledger_rows.append(ledger_row)
    
    # Step 4: Append rows to the ledger CSV file
    kit.append_ledger('data/ledger.csv', ledger_rows, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Step 5: Calculate daily totals and write to daily_totals.csv
    daily_totals = {}
    for order in orders:
        date = order['date']
        currency = order['currency']
        amount = float(order['amount'])
        
        if date not in daily_totals:
            daily_totals[date] = {}
        if currency not in daily_totals[date]:
            daily_totals[date][currency] = 0.0
        
        daily_totals[date][currency] += amount
    
    # Round the totals to 2 decimals
    for date, currency_totals in daily_totals.items():
        for currency, total in currency_totals.items():
            currency_totals[currency] = round(total, 2)
    
    # Write the daily_totals to CSV
    with open('out/daily_totals.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['date', 'currency', 'total'])
        for date, currency_totals in daily_totals.items():
            for currency, total in currency_totals.items():
                writer.writerow([date, currency, total])

