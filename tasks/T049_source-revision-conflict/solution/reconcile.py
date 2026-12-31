"""Resolve revocations in reverse chronology and update compiled catalogs."""
import json


def resolve(events):
    inactive = set()
    winners = {"de":{}, "ja":{}}
    rejected = set()
    for event in sorted(events, key=lambda row:-row["seq"]):
        n = event["seq"]
        if n in inactive:
            continue
        if event["action"] == "retract":
            inactive.add(event["target"])
            continue
        loc, key = event["locale"], event["key"]
        if key not in winners[loc]:
            winners[loc][key] = n
            if event["action"] == "reject":
                rejected.add((loc, key))
    return inactive, winners, rejected


def generate(ws):
    def read(path):
        return json.loads((ws/path).read_bytes())

    original = read("qa/decisions.json")
    _, before, _ = resolve(original)
    inactive, winners, rejected = resolve(original + read("qa/amendments.json"))
    changes = {}
    for lang, final in winners.items():
        old = before[lang]
        changes[lang] = {k: [old.get(k), final.get(k)] for k in sorted(old.keys() | final.keys())
                         if old.get(k) != final.get(k)}
    source = read("source/en.json")["strings"]
    blocked = {}
    for loc in winners:
        path = ws / "deliverables" / (loc+".json")
        catalog = json.loads(path.read_bytes())
        # All otherwise eligible translations differ from English in this dataset.
        blocked[loc] = sorted(k for lang,k in rejected if lang == loc and catalog[k] != source[k])
        for key in blocked[loc]:
            catalog[key] = source[key]
        path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf8")
    report = dict(inactive=sorted(inactive), winners=winners, blocked=blocked, changes=changes)
    (ws/"reports/decision-audit.json").write_text(json.dumps(report, indent=2), encoding="utf8")
