
import csv
from datetime import datetime

def run(kit):
    # Read the orders.csv file
    orders = kit.read_csv('data/orders.csv')
    
    # Initialize a dictionary to store totals by date and currency
    totals = {}
    
    # Process each order
    for order in orders:
        order_id = order['order_id']
        date_str = order['date']
        amount = float(order['amount'])
        currency = order['currency']
        
        # If the order is paid
        if order['status'] == 'paid':
            # Calculate the total amount for the current date and currency
            if date_str not in totals:
                totals[date_str] = {currency: 0}
            totals[date_str][currency] += amount
            
            # Append the order to the ledger file
            kit.append_ledger(
                'data/ledger.csv',
                [{'date': date_str, 'order_id': order_id, 'account': 'sales', 'amount': amount, 'currency': currency}],
                ['date', 'order_id', 'account', 'amount', 'currency']
            )
    
    # Write the daily_totals.csv file
    with open('out/daily_totals.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['date', 'currency', 'total'])
        for date_str, currency_totals in totals.items():
            for currency, total in currency_totals.items():
                writer.writerow([date_str, currency, round(total, 2)])

# Example usage (not required for the function to run)
# kit = Kit()  # This is a placeholder for the kit object
# run(kit)
