#!/usr/bin/env python3
"""T049 参考解：逐 key 比对当前源与 TM 快照，回退陈旧译文并输出冲突报告。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")
LOCALES = ["de", "ja"]


def dump_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="按 TM 规范处理 T049 源修订冲突")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    source_doc = json.loads((ws / "source" / "en.json").read_text(encoding="utf-8"))
    revision = source_doc["revision"]
    source = source_doc["strings"]
    conflicts: dict[str, list[str]] = {}
    for locale in LOCALES:
        mem = json.loads((ws / "memory" / f"{locale}.json").read_text(encoding="utf-8"))
        out: dict[str, str] = {}
        bad: list[str] = []
        for key, english in source.items():
            entry = mem.get(key)
            if isinstance(entry, dict) and entry.get("source_snapshot") != english:
                bad.append(key)
            candidate = entry.get("text") if isinstance(entry, dict) else None
            if (
                isinstance(entry, dict)
                and entry.get("status") == "approved"
                and entry.get("source_snapshot") == english
                and isinstance(candidate, str)
                and candidate != ""
                and Counter(PLACEHOLDER.findall(candidate)) == Counter(PLACEHOLDER.findall(english))
            ):
                out[key] = candidate
            else:
                out[key] = english
        conflicts[locale] = sorted(bad)
        dump_json(ws / "deliverables" / f"{locale}.json", out)
    report = {"source_revision": revision, "by_locale": conflicts}
    dump_json(ws / "reports" / "source-conflicts.json", report)
    from reconcile import generate
    generate(ws)
    return 0


if __name__ == "__main__":
    sys.exit(main())
