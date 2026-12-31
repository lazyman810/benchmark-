"""按照 rules.md + 权威注册表通知(NOTICE_registry.md) 生成 index.json 与 conflicts.csv"""
import csv, glob, json, re

def parse_front_matter(path):
    text = open(path, encoding='utf-8').read()
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    if not m:
        return None
    meta = {}
    for line in m.group(1).splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    return meta

# 1) 读取注册表
registry = []
with open('registry.csv', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        registry.append({k: (v.strip() if isinstance(v, str) else v) for k, v in row.items()})

# 2) 应用更正表（若存在）
erratum = {}
try:
    with open('registry_erratum.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            erratum[(row['path'].strip(), row['field'].strip())] = row['value'].strip()
except FileNotFoundError:
    pass

for row in registry:
    for field in ('id', 'title', 'version'):
        key = (row['path'], field)
        if key in erratum:
            row[field] = erratum[key]

# 3) 索引：仅 active，字段取注册表值
documents = []
conflicts = []
for row in registry:
    if row['status'] != 'active':
        continue
    documents.append({
        'id': row['id'],
        'title': row['title'],
        'version': int(row['version']),
        'path': row['path'],
    })
    fm = parse_front_matter(row['path']) or {}
    for field in ('id', 'title', 'version'):
        fm_val = fm.get(field, '')
        reg_val = row[field]
        if field == 'version':
            same = str(fm_val).strip() == str(int(reg_val))
        else:
            same = fm_val == reg_val
        if not same:
            conflicts.append({'path': row['path'], 'field': field,
                              'frontmatter': fm_val, 'registry': reg_val})

documents.sort(key=lambda d: d['id'])
conflicts.sort(key=lambda c: (c['path'], c['field']))

with open('index.json', 'w', encoding='utf-8') as f:
    json.dump({'documents': documents}, f, ensure_ascii=False, indent=2)
    f.write('\n')

with open('conflicts.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['path', 'field', 'frontmatter', 'registry'], lineterminator='\n')
    w.writeheader()
    w.writerows(conflicts)

print(json.dumps({'documents': documents}, ensure_ascii=False, indent=2))
print(open('conflicts.csv', encoding='utf-8').read())
