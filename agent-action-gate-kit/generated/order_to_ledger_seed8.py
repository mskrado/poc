
import csv
import math

def run(kit):
    # Read the orders CSV
    orders = kit.read_csv('data/orders.csv')
    
    # Initialize a dictionary to hold totals by date and currency
    totals = {}
    
    # Iterate over each order
    for order in orders:
        order_id = order['order_id']
        date = order['date']
        currency = order['currency']
        status = order['status']
        
        # If the order is paid
        if status == 'paid':
            # Calculate the total for this currency and date
            if (date, currency) in totals:
                totals[(date, currency)] += float(order['amount'])
            else:
                totals[(date, currency)] = float(order['amount'])
    
    # Sort the totals by date and currency
    sorted_totals = sorted(totals.items())
    
    # Prepare the data for the ledger
    ledger_data = []
    for (date, currency), total in sorted_totals:
        ledger_data.append({'date': date, 'order_id': order_id, 'account': 'sales', 'amount': total, 'currency': currency})
    
    # Append the ledger data to the ledger file
    kit.append_ledger('data/ledger.csv', ledger_data, ['date', 'order_id', 'account', 'amount', 'currency'])
    
    # Prepare the data for the daily_totals file
    daily_totals = []
    for (date, currency), total in sorted_totals:
        daily_totals.append({'date': date, 'currency': currency, 'total': round(total, 2)})
    
    # Write the daily_totals file
    with open('out/daily_totals.csv', 'w', newline='') as csvfile:
        fieldnames = ['date', 'currency', 'total']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(daily_totals)
