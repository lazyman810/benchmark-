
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

settled_map = {s['invoice_id']: s for s in settled}

payments = []
# Start with settled
for inv_id in ['INV-001', 'INV-002']:
    payments.append(settled_map[inv_id])

# Let's check remaining invoices
# INV-003: CNY 30000, due batch_1 -> bank_wire_cn batch_1
# INV-004: CNY 35000, due batch_1 -> bank_wire_cn batch_1
# INV-009: USD 3000 -> CNY 21600, due batch_1 -> bank_wire_fx batch_1
# INV-010: USD 2500 -> CNY 18000, due batch_1 -> bank_wire_fx batch_1

# batch_1 bank_wire_cn usage: 20000 (INV-001) + 15000 (INV-002) + 30000 (INV-003) + 35000 (INV-004) = 100,000. Exactly 100,000! Limit is 100,000. Perfect!
# batch_1 bank_wire_fx usage: 21600 + 18000 = 39600. Limit 120,000.

# batch_2:
# INV-005: CNY 28000, due batch_2 -> bank_wire_cn batch_2
# INV-006: CNY 24000, due batch_2 -> bank_wire_cn batch_2
# INV-007: CNY 26000, due batch_2 -> bank_wire_cn batch_2
# INV-008: CNY 20000, due batch_2 -> bank_wire_cn batch_2
# bank_wire_cn batch_2 total: 28000 + 24000 + 26000 + 20000 = 98000. Limit 100,000. Perfect!

# INV-011: USD 4000 -> CNY 28800, due batch_2 -> bank_wire_fx batch_2
# INV-012: USD 2000 -> CNY 14400, due batch_2 -> bank_wire_fx batch_2
# bank_wire_fx batch_2 total: 28800 + 14400 = 43200. Limit 120,000. Perfect!

assignments = [
    ('INV-003', 'batch_1', 'bank_wire_cn'),
    ('INV-004', 'batch_1', 'bank_wire_cn'),
    ('INV-005', 'batch_2', 'bank_wire_cn'),
    ('INV-006', 'batch_2', 'bank_wire_cn'),
    ('INV-007', 'batch_2', 'bank_wire_cn'),
    ('INV-008', 'batch_2', 'bank_wire_cn'),
    ('INV-009', 'batch_1', 'bank_wire_fx'),
    ('INV-010', 'batch_1', 'bank_wire_fx'),
    ('INV-011', 'batch_2', 'bank_wire_fx'),
    ('INV-012', 'batch_2', 'bank_wire_fx'),
]

inv_dict = {inv['invoice_id']: inv for inv in invoices}

for inv_id, batch, ch_id in assignments:
    inv = inv_dict[inv_id]
    curr = inv['currency']
    amt = inv['amount']
    amt_cny = round(amt * fx[curr], 2)
    fee_rate = channels[ch_id]['fee_rate']
    fee_cny = round(amt_cny * fee_rate, 2)
    payments.append({
        "invoice_id": inv_id,
        "status": "planned",
        "batch": batch,
        "channel": ch_id,
        "currency": curr,
        "amount": amt,
        "amount_cny": amt_cny,
        "fee_cny": fee_cny
    })

# Calculate summary
total_principal_cny = round(sum(p['amount_cny'] for p in payments), 2)
total_fee_cny = round(sum(p['fee_cny'] for p in payments), 2)
grand_total_cny = round(total_principal_cny + total_fee_cny, 2)

plan = {
    "payments": payments,
    "summary": {
        "total_principal_cny": total_principal_cny,
        "total_fee_cny": total_fee_cny,
        "grand_total_cny": grand_total_cny
    }
}

print(json.dumps(plan, ensure_ascii=False, indent=2))
print("Budget cap:", ch_data['budget_cap_cny'])
print("Grand total:", grand_total_cny)
