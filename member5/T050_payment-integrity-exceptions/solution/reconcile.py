"""Rebuild the rebate waterfall on eligible gross payments."""
import json


def settle(batch, history, caps):
    balances = {item["invoice_id"]: item["amount_cny"] for item in batch["items"]}
    latest = {r["id"]:r for r in sorted(history, key=lambda r:r["version"])}
    rows = []
    for r in sorted(latest.values(), key=lambda r:(r["seq"], r["id"])):
        if r["status"] != "posted":
            continue
        keys = [k for k in r["eligible"] if balances.get(k, 0) > 0]
        limits = {k: min(balances[k], caps.get(r["id"], {}).get(k, balances[k])) for k in keys}
        spend = min(r["cny"], sum(limits.values()))
        left = spend
        amounts = {}
        while left:
            pool = sum(balances[k] for k in keys)
            saturated = [k for k in keys if left * balances[k] >= limits[k] * pool]
            if saturated:
                for k in saturated:
                    amounts[k] = limits[k]
                    left -= limits[k]
                    keys.remove(k)
                continue
            shares = {k: divmod(left * balances[k], pool) for k in keys}
            extra = left - sum(q for q, rem in shares.values())
            order = sorted(keys, key=lambda k: (-shares[k][1], k))
            amounts.update({k: shares[k][0] + int(idx < extra) for idx, k in enumerate(order)})
            break
        for k,v in amounts.items():
            balances[k] -= v
        rows.append(dict(id=r["id"], version=r["version"], unused=r["cny"]-spend,
                         applied={k:v for k,v in amounts.items() if v}))
    return dict(credits=rows, net=balances, net_total=sum(balances.values()))


def generate(ws):
    data = settle(json.loads((ws/"deliverables/payment_batch.json").read_bytes()),
                  json.loads((ws/"offsets.json").read_bytes()),
                  json.loads((ws/"caps.json").read_bytes()) if (ws/"caps.json").is_file() else {})
    (ws/"reports").mkdir(exist_ok=True)
    (ws/"reports/offsets.json").write_text(json.dumps(data, indent=2), encoding="utf8")
