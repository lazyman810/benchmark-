import csv, json, pathlib

IN_SCOPE_TOPICS = {'policy', 'finance'}

def parse(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    assert lines[0].strip() == '---', path
    meta, i = {}, 1
    while i < len(lines) and lines[i].strip() != '---':
        k, _, v = lines[i].partition(':')
        meta[k.strip()] = v.strip()
        i += 1
    return meta

docs, excluded = [], []
for path in sorted(pathlib.Path('docs').glob('*.md')):
    meta = parse(path)
    status, topic = meta.get('status'), meta.get('topic')
    if status == 'archived':
        excluded.append({'path': path.as_posix(), 'reason': 'archived'})
    elif topic in IN_SCOPE_TOPICS:
        docs.append({'id': path.stem, 'title': meta['title'], 'topic': topic,
                     'path': path.as_posix()})
    else:
        excluded.append({'path': path.as_posix(), 'reason': 'topic-out-of-scope'})

docs.sort(key=lambda d: d['id'])
excluded.sort(key=lambda e: e['path'])

pathlib.Path('index.json').write_text(
    json.dumps({'documents': docs}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
with open('excluded.csv', 'w', encoding='utf-8', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['path', 'reason'], lineterminator='\n')
    w.writeheader()
    w.writerows(excluded)

print(open('index.json', encoding='utf-8').read())
print(open('excluded.csv', encoding='utf-8').read())
