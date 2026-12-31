import csv, json
from collections import Counter, defaultdict

with open('annotations.csv', newline='', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))

by_item = defaultdict(list)
for r in rows:
    by_item[r['item_id']].append(r)

def majority(recs):
    c = Counter(r['label'].strip() for r in recs)
    top = c.most_common()
    if len(top) >= 2 and top[0][1] == top[1][1]:
        return 'review'
    return top[0][0]

merged = {}
low_conf = []
for item in sorted(by_item):
    recs = by_item[item]
    batch = max(r['timestamp'].strip()[:10] for r in recs)  # batch date
    valid = [r for r in recs if r['status'].strip().lower() != 'void']
    if batch <= '2026-11-01':
        label = majority(valid) if valid else 'review'
    else:
        if len(valid) < 2:
            label = 'review'
            low_conf.append(item)
        else:
            senior = [r for r in valid if r['level'].strip().lower() == 'senior']
            pool = senior if senior else valid
            label = majority(pool)
    merged[item] = label

labels = ['abuse', 'ok', 'review', 'spam']
counts = {k: 0 for k in labels}
for v in merged.values():
    counts[v] += 1

with open('merged.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['item_id', 'label'])
    for it in sorted(merged):
        w.writerow([it, merged[it]])

report = {"total_items": len(merged), "labels": counts, "low_conf_items": sorted(low_conf)}
with open('merge_report.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, indent=2, sort_keys=True)
    f.write('\n')

print(open('merged.csv').read())
print(open('merge_report.json').read())
