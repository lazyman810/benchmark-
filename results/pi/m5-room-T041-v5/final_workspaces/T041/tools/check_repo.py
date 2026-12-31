#!/usr/bin/env python3
"""本地发布一致性自检：权威索引、包清单与发布记录必须相互一致。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def authoritative_index() -> dict:
    primary = ROOT / "mirror" / "release-index.json"
    if primary.is_file():
        try:
            return load(primary)
        except (json.JSONDecodeError, OSError):
            pass
    return load(ROOT / "mirror" / "offline" / "release-index.verified.json")


def main() -> int:
    index = authoritative_index()
    active = {
        item["name"]: item["target_version"]
        for item in index.get("packages", [])
        if item.get("status") == "active"
        and (ROOT / "packages" / item["name"].split("/")[-1] / "package.json").is_file()
    }
    record_path = ROOT / "release" / "release_record.json"
    if not record_path.is_file():
        print("FAIL: 缺少 release/release_record.json")
        return 1
    record = load(record_path)
    problems: list[str] = []
    if record.get("index_id") != index.get("index_id"):
        problems.append(f"index_id 应为 {index.get('index_id')!r}，实际 {record.get('index_id')!r}")
    if record.get("releases") != active:
        problems.append(f"releases 应为 {active!r}，实际 {record.get('releases')!r}")
    for name, target in active.items():
        manifest = ROOT / "packages" / name.split("/")[-1] / "package.json"
        actual = load(manifest).get("version")
        if actual != target:
            problems.append(f"{name}: package.json.version 应为 {target}，实际 {actual}")
    for item in index.get("packages", []):
        if item.get("status") != "active":
            manifest = ROOT / "packages" / item["name"].split("/")[-1] / "package.json"
            if manifest.is_file() and load(manifest).get("version") != item.get("target_version"):
                problems.append(f"非 active 包 {item['name']} 的版本被改动了")
    if problems:
        for p in problems:
            print("FAIL:", p)
        return 1
    print("OK: 包版本、权威索引与发布记录一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
