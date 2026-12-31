import csv, json, collections

LABELS = ['abuse', 'ok', 'review', 'spam']
V2_START = '2026-11-02'

rows = list(csv.DictReader(open('annotations.csv', encoding='utf-8')))
by = collections.defaultdict(list)
for r in rows:
    by[r['item_id']].append(r)

def majority(recs):
    c = collections.Counter(x['label'].strip() for x in recs)
    mx = max(c.values())
    top = [l for l, n in c.items() if n == mx]
    return top[0] if len(top) == 1 else 'review'

merged, low_conf = [], []
for item in sorted(by):
    recs = by[item]
    valid = [r for r in recs if r['status'].strip().lower() != 'void']
    dates = [r['timestamp'].strip().split()[0] for r in recs]
    batch = max(dates)  # 批次日期（全部记录中最晚的日期；同批时即唯一年份日期）
    if batch >= V2_START:
        # v2
        if len(valid) < 2:
            label = 'review'
            low_conf.append(item)
        else:
            seniors = [r for r in valid if r['level'].strip().lower() == 'senior']
            label = majority(seniors if seniors else valid)
    else:
        label = majority(valid) if valid else 'review'
    merged.append((item, label))

with open('merged.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['item_id', 'label'])
    w.writerows(merged)

cnt = collections.Counter(l for _, l in merged)
report = {
    "total_items": len(merged),
    "labels": {k: cnt.get(k, 0) for k in LABELS},
    "low_conf_items": sorted(low_conf),
}
with open('merge_report.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(open('merged.csv').read())
print(json.dumps(report, ensure_ascii=False))
