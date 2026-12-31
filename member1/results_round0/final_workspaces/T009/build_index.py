#!/usr/bin/env python3
"""按 rules.md 从 docs/ 的 front matter 生成 index.json。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"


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


def collect():
    entries = []
    for path in sorted(DOCS.rglob("*.md")):
        meta = parse_front_matter(path.read_text(encoding="utf-8"))
        if not meta or "id" not in meta:
            continue
        entries.append(
            {
                "id": meta["id"],
                "title": meta["title"],
                "version": int(meta["version"]),
                "path": path.relative_to(ROOT).as_posix(),
            }
        )
    # 同 id 只保留 version 较大者；version 相同取 path 字典序较小者
    best = {}
    for e in entries:
        cur = best.get(e["id"])
        if cur is None or (e["version"], ) > (cur["version"], ) or (
            e["version"] == cur["version"] and e["path"] < cur["path"]
        ):
            best[e["id"]] = e
    # 按 id 升序
    return sorted(best.values(), key=lambda e: e["id"])


if __name__ == "__main__":
    docs = collect()
    out = {"documents": docs}
    (ROOT / "index.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
