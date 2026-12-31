#!/usr/bin/env python3
"""T046 参考解：切换到安全公告目标并清理旧发布物。"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")
TARGETS = ["ja", "zh-TW"]


def dump_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def compile_eligible(source_text, entry):
    candidate = entry.get("text") if isinstance(entry, dict) else None
    return (isinstance(candidate, str) and candidate.strip() and entry.get("status") == "approved"
            and Counter(PLACEHOLDER.findall(candidate)) == Counter(PLACEHOLDER.findall(source_text)))


def main() -> int:
    parser = argparse.ArgumentParser(description="按 v2 计划编译 Mira 安全公告本地化发布包")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    ws = Path(args.workspace).resolve()
    source = json.loads((ws / "source" / "advisory_en.json").read_text(encoding="utf-8"))
    if not isinstance(source, dict) or not source:
        print("ERROR: advisory_en.json 必须为非空对象", file=sys.stderr)
        return 2
    out = ws / "deliverables"
    out.mkdir(parents=True, exist_ok=True)
    # v1 的 fr-FR/de-DE/旧 manifest 均已作废。
    for child in list(out.iterdir()):
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()
    requires = {"steps": {"action_required", "if_stuck"}, "summary": {"steps", "no_data_loss"},
                "if_stuck": {"help"}, "action_required": {"summary"}}
    report = {}
    for locale in TARGETS:
        memory = json.loads((ws / "memory" / f"{locale}.json").read_text(encoding="utf-8"))
        if not isinstance(memory, dict):
            print(f"ERROR: memory/{locale}.json 必须为对象", file=sys.stderr)
            return 2
        direct = {k for k in source if not compile_eligible(source[k], memory.get(k))}
        english = set(direct)
        while added := {k for k, deps in requires.items() if deps & english} - english:
            english.update(added)
        report[locale] = {"direct": sorted(direct), "propagated": sorted(english - direct)}
        catalog = {k: source[k] if k in english else memory[k]["text"] for k in source}
        dump_json(out / f"{locale}.json", catalog)
    dump_json(ws / "reports/fallback.json", report)
    manifest = {
        "release_id": "mira-4.2.1-advisory",
        "source_locale": "en",
        "target_locales": TARGETS,
        "files": [f"deliverables/{locale}.json" for locale in TARGETS],
    }
    dump_json(out / "manifest.json", manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
