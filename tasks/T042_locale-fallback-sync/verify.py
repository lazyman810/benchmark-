#!/usr/bin/env python3
"""T042 验收器：比较最终语言文件和同步报告的语义值。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker, read_json, sha256_file  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"
PROTECTED = [
    "baseline/zh-CN.json", "baseline/ja-JP.json",
    "locales/en.json",
    "incoming/verified/translation_pack.snapshot.json",
    "localization/POLICY.md",
]


def canonical(plan):
    """Order matters between waves only. Sorting lists retains duplicate errors."""
    if not isinstance(plan, dict) or set(plan) != {"direct", "reuse", "waves"}:
        return None
    def names(seq):
        return isinstance(seq, list) and all(isinstance(v, str) for v in seq)
    if not names(plan["direct"]) or not isinstance(plan["waves"], list):
        return None
    waves = []
    for wave in plan["waves"]:
        if not isinstance(wave, list) or not all(names(group) for group in wave):
            return None
        waves.append(sorted(sorted(group) for group in wave))
    if not isinstance(plan["reuse"], dict) or not all(type(v) is int for v in plan["reuse"].values()):
        return None
    return sorted(plan["direct"]), plan["reuse"], waves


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
    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "input/localization/components.json"
    actual = workspace / "localization/components.json"
    c.check("localization/components.json 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    try:
        result = json.loads((workspace / "reports/rebuild.json").read_bytes())
    except (ValueError, OSError):
        result = None
    gold = json.loads((TASK_DIR / "solution/expected/reports/rebuild.json").read_bytes())
    c.check("重建报告覆盖两语种", isinstance(result, dict) and set(result) == set(gold), "语种集合不符")
    for locale in gold:
        value = result.get(locale) if isinstance(result, dict) else None
        c.check(f"{locale} 直接失效项、预编译复用、组件分组和依赖轮次正确",
                canonical(value) == canonical(gold[locale]), "核对可见文字、内嵌方向、整组复用和跨组先后")
    stock = workspace / "localization/prebuild.json"
    c.check("保留预编译快照", stock.is_file() and sha256_file(stock) ==
            sha256_file(TASK_DIR / "updates/prebuild.json"), "快照丢失或改写")
    quarantine = workspace / "incoming/quarantine/translation_pack.failed.json"
    c.check("主包仍处于隔离状态", not (workspace/"incoming/translation_pack.json").exists()
            and quarantine.is_file() and sha256_file(quarantine) == sha256_file(TASK_DIR/"input/incoming/translation_pack.json"),
            "只读翻译包被改动")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
