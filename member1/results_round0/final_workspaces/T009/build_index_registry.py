#!/usr/bin/env python3
"""按权威注册表 registry.csv（NOTICE_registry.md）修正 index.json 并生成 conflicts.csv。"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
REGISTRY = ROOT / "registry.csv"
FIELDS = ["id", "title", "version"]


def parse_front_matter(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    meta = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return meta
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return None


def main():
    with REGISTRY.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    documents, conflicts = [], []
    for r in rows:
        if (r["status"] or "").strip() != "active":
            continue  # withdrawn：不入索引，也不写入 conflicts.csv
        path = r["path"].strip()
        reg = {
            "id": r["id"].strip(),
            "title": r["title"].strip(),
            "version": int(r["version"]),
            "path": path,
        }
        documents.append(reg)

        fm = parse_front_matter((ROOT / path).read_text(encoding="utf-8")) or {}
        for field in FIELDS:
            fm_val = fm.get(field)
            if fm_val is None:
                continue
            reg_val = reg[field]
            if fm_val != str(reg_val):
                conflicts.append(
                    {
                        "path": path,
                        "field": field,
                        "frontmatter": fm_val,
                        "registry": str(reg_val),
                    }
                )

    documents.sort(key=lambda d: d["id"])
    conflicts.sort(key=lambda c: (c["path"], c["field"]))

    (ROOT / "index.json").write_text(
        json.dumps({"documents": documents}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    with (ROOT / "conflicts.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "field", "frontmatter", "registry"])
        w.writeheader()
        w.writerows(conflicts)

    print(json.dumps({"documents": documents}, ensure_ascii=False, indent=2))
    print(len(conflicts), "conflicts")


if __name__ == "__main__":
    main()
