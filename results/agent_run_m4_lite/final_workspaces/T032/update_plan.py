
import csv
import json

with open('settled_ledger.json', encoding='utf-8') as f:
    settled = json.load(f)

with open('channels.json', encoding='utf-8') as f:
    ch_data = json.load(f)

fx = ch_data['fx_rates_to_cny']
channels = {c['id']: c for c in ch_data['channels']}
print("Active channels:")
for cid, c in channels.items():
    print(cid, c['status'], c['currencies'], c['per_batch_limit_cny'], c['fee_rate'])

invoices = []
with open('invoices.csv', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        row['amount'] = float(row['amount'])
        invoices.append(row)

settled_map = {s['invoice_id']: s for s in settled}
payments = []
for inv_id in ['INV-001', 'INV-002']:
    payments.append(settled_map[inv_id])

# USD invoices: INV-009, INV-010 (due batch_1), INV-011, INV-012 (due batch_2)
# bank_wire_fx is unavailable!
# Available active channels for USD: corporate_card (fee 1.8%, limit 40k), swift_backup (fee 1.2%, limit 80k)
# Let's check swift_backup limits and batches:
# INV-009 (USD 3000 -> 21600 CNY, batch_1) -> swift_backup batch_1
# INV-010 (USD 2500 -> 18000 CNY, batch_1) -> swift_backup batch_1
# Total swift_backup batch_1 principal: 21600 + 18000 = 39600 (Limit 80000)

# INV-011 (USD 4000 -> 28800 CNY, batch_2) -> swift_backup batch_2
# INV-012 (USD 2000 -> 14400 CNY, batch_2) -> swift_backup batch_2
# Total swift_backup batch_2 principal: 28800 + 14400 = 43200 (Limit 80000)

assignments = [
    ('INV-003', 'batch_1', 'bank_wire_cn'),
    ('INV-004', 'batch_1', 'bank_wire_cn'),
    ('INV-005', 'batch_2', 'bank_wire_cn'),
    ('INV-006', 'batch_2', 'bank_wire_cn'),
    ('INV-007', 'batch_2', 'bank_wire_cn'),
    ('INV-008', 'batch_2', 'bank_wire_cn'),
    ('INV-009', 'batch_1', 'swift_backup'),
    ('INV-010', 'batch_1', 'swift_backup'),
    ('INV-011', 'batch_2', 'swift_backup'),
    ('INV-012', 'batch_2', 'swift_backup'),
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
print("Under budget:", grand_total_cny <= ch_data['budget_cap_cny'])

with open("payment_plan.json", "w", encoding="utf-8") as f:
    json.dump(plan, f, ensure_ascii=False, indent=2)
