#!/usr/bin/env python3
"""Apply guidelines.md priority rules to labels.csv and write qa_report.json.

Fallback checker used because tools/check_labels.py is unavailable (see tools/NOTICE.md).
Rules are parsed from guidelines.md at runtime, so any guidelines update is picked
up automatically. A snapshot of the original labels is kept for changed_ids.
"""
import csv, json, os, re

GUIDE = "guidelines.md"
DATA = "labels.csv"
REPORT = "qa_report.json"
SNAPSHOT = os.path.join("scripts", "original_labels.csv")


def parse_rules(text):
    """Return (rules, default_label).

    rules: list of (num, keywords, negated, target_label) in priority order.
    """
    rules = []
    default = None
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)[.、)]\s*(.+?)\s*$", line)
        if not m:
            continue
        num, body = m.group(1), m.group(2)
        labels = re.findall(r"`([^`]+)`", body)
        if not labels:
            continue
        target = labels[-1].strip()
        cond = body.rsplit("`", 2)[0] if body.count("`") >= 2 else body
        kws = re.findall(r"[“\"'‘]([^”\"'’]+)[”\"'’]", cond)
        if kws and "包含" in cond and "其余" not in cond:
            negated = bool(re.search(r"(不包含|不含|不包括|不出现|没有)", cond))
            rules.append((num, kws, negated, target))
        else:
            default = target
    rules.sort(key=lambda r: int(r[0]))
    return rules, default


def classify(text, rules, default):
    for _num, kws, negated, target in rules:
        hit = any(k in text for k in kws)
        if negated:
            if not hit:
                return target
        elif hit:
            return target
    return default


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    guide = open(GUIDE, encoding="utf-8").read()
    rules, default = parse_rules(guide)
    print("parsed priority rules:")
    for r in rules:
        print("  ", r)
    print("default:", default)
    assert default, "no else/default rule found"

    rows = read_rows(DATA)
    fields = list(rows[0].keys())

    if not os.path.exists(SNAPSHOT):
        os.makedirs(os.path.dirname(SNAPSHOT), exist_ok=True)
        with open(SNAPSHOT, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    orig = {int(r["id"]): r["label"] for r in read_rows(SNAPSHOT)}

    for r in rows:
        r["label"] = classify(r["text"], rules, default)

    with open(DATA, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    counts = {k: 0 for k in ("ok", "review", "spam", "urgent")}
    changed = []
    for r in rows:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
        if orig.get(int(r["id"])) != r["label"]:
            changed.append(int(r["id"]))
    changed.sort()

    report = {"total": len(rows), "changed_ids": changed, "label_counts": counts}
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
