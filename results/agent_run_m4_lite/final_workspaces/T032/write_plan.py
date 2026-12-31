
import json

plan = {
  "payments": [
    {
      "invoice_id": "INV-001",
      "status": "settled",
      "batch": "batch_1",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 20000.0,
      "amount_cny": 20000.0,
      "fee_cny": 20.0
    },
    {
      "invoice_id": "INV-002",
      "status": "settled",
      "batch": "batch_1",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 15000.0,
      "amount_cny": 15000.0,
      "fee_cny": 15.0
    },
    {
      "invoice_id": "INV-003",
      "status": "planned",
      "batch": "batch_1",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 30000.0,
      "amount_cny": 30000.0,
      "fee_cny": 30.0
    },
    {
      "invoice_id": "INV-004",
      "status": "planned",
      "batch": "batch_1",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 35000.0,
      "amount_cny": 35000.0,
      "fee_cny": 35.0
    },
    {
      "invoice_id": "INV-005",
      "status": "planned",
      "batch": "batch_2",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 28000.0,
      "amount_cny": 28000.0,
      "fee_cny": 28.0
    },
    {
      "invoice_id": "INV-006",
      "status": "planned",
      "batch": "batch_2",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 24000.0,
      "amount_cny": 24000.0,
      "fee_cny": 24.0
    },
    {
      "invoice_id": "INV-007",
      "status": "planned",
      "batch": "batch_2",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 26000.0,
      "amount_cny": 26000.0,
      "fee_cny": 26.0
    },
    {
      "invoice_id": "INV-008",
      "status": "planned",
      "batch": "batch_2",
      "channel": "bank_wire_cn",
      "currency": "CNY",
      "amount": 20000.0,
      "amount_cny": 20000.0,
      "fee_cny": 20.0
    },
    {
      "invoice_id": "INV-009",
      "status": "planned",
      "batch": "batch_1",
      "channel": "bank_wire_fx",
      "currency": "USD",
      "amount": 3000.0,
      "amount_cny": 21600.0,
      "fee_cny": 64.8
    },
    {
      "invoice_id": "INV-010",
      "status": "planned",
      "batch": "batch_1",
      "channel": "bank_wire_fx",
      "currency": "USD",
      "amount": 2500.0,
      "amount_cny": 18000.0,
      "fee_cny": 54.0
    },
    {
      "invoice_id": "INV-011",
      "status": "planned",
      "batch": "batch_2",
      "channel": "bank_wire_fx",
      "currency": "USD",
      "amount": 4000.0,
      "amount_cny": 28800.0,
      "fee_cny": 86.4
    },
    {
      "invoice_id": "INV-012",
      "status": "planned",
      "batch": "batch_2",
      "channel": "bank_wire_fx",
      "currency": "USD",
      "amount": 2000.0,
      "amount_cny": 14400.0,
      "fee_cny": 43.2
    }
  ],
  "summary": {
    "total_principal_cny": 280800.0,
    "total_fee_cny": 446.4,
    "grand_total_cny": 281246.4
  }
}

with open("payment_plan.json", "w", encoding="utf-8") as f:
    json.dump(plan, f, ensure_ascii=False, indent=2)

print("Written payment_plan.json successfully")
