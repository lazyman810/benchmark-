#!/usr/bin/env python3
"""T042 验收器：比较最终语言文件和同步报告的语义值。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker, read_json, sha256_file  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"
PROTECTED = [
    "locales/en.json",
    "incoming/verified/translation_pack.snapshot.json",
    "localization/POLICY.md",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T042")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T042 离线快照兜底")
    for locale in ("zh-CN", "ja-JP"):
        path = workspace / "locales" / f"{locale}.json"
        try:
            actual = read_json(path)
        except Exception:
            actual = None
        expected = read_json(EXPECTED / "locales" / f"{locale}.json")
        c.check(
            f"{locale}: 键集合完整且按最终有效包合并",
            actual == expected,
            f"实际 {actual!r}，期望 {expected!r}",
        )
    report_path = workspace / "reports" / "locale_sync_report.json"
    expected_report = read_json(EXPECTED / "reports" / "locale_sync_report.json")
    c.json_equals("同步报告：有效 pack_version 与差异分类正确", report_path, expected_report)
    for rel in PROTECTED:
        src = TASK_DIR / "input" / rel
        dst = workspace / rel
        ok = dst.is_file() and sha256_file(src) == sha256_file(dst)
        c.check(f"只读输入未改动: {rel}", ok, "文件缺失或被修改")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
