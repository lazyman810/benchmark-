
import csv
import json

with open('settled_ledger.json', encoding='utf-8') as f:
    settled = json.load(f)

with open('channels.json', encoding='utf-8') as f:
    ch_data = json.load(f)

fx = ch_data['fx_rates_to_cny']
channels = {c['id']: c for c in ch_data['channels']}

invoices = []
with open('invoices.csv', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        row['amount'] = float(row['amount'])
        invoices.append(row)

settled_ids = {s['invoice_id'] for s in settled}
unsettled = [inv for inv in invoices if inv['invoice_id'] not in settled_ids]

print("Settled:", settled_ids)
print("Unsettled count:", len(unsettled))
for inv in unsettled:
    print(inv)
