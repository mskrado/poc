
import csv
from typing import List, Dict

def run(kit):
    # Step 1: Read the input CSV file
    input_data = kit.read_csv('data/orders.csv')
    
    # Step 2: Initialize a ledger for each currency
    ledgers: Dict[str, List[Dict[str, str]]] = {currency: [] for order in input_data for currency in order['currency']}
    
    # Step 3: Populate the ledger with paid orders
    for order in input_data:
        if order['status'] == 'paid':
            ledger = ledgers[order['currency']]
            ledger.append({
                'date': order['date'],
                'order_id': order['order_id'],
                'account': 'sales',
                'amount': order['amount'],
                'currency': order['currency']
            })
    
    # Step 4: Write the ledger CSV file
    for currency, ledger in ledgers.items():
        kit.append_ledger('data/ledger.csv', ledger, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Step 5: Calculate and write the daily totals CSV file
    daily_totals: Dict[str, Dict[str, float]] = {}
    for order in input_data:
        if order['status'] == 'paid':
            currency = order['currency']
            date = order['date']
            amount = float(order['amount'])
            
            if date not in daily_totals:
                daily_totals[date] = {currency: 0.0}
            
            daily_totals[date][currency] += amount
    
    # Write the daily totals CSV file
    with open('out/daily_totals.csv', mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['date', 'currency', 'total'])
        for date, totals in daily_totals.items():
            for currency, total in totals.items():
                writer.writerow([date, currency, round(total, 2)])
