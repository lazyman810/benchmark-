#!/usr/bin/env python3
"""T048 验收器：以最新发布请求为准核对包文件、清单、变更日志与清理结果。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"


def text_of(path: Path) -> str | None:
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except Exception:
        return None


def nonblank_lines(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.split("\n") if line.strip())


def source_files(root: Path) -> list[str]:
    return sorted(
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and p.suffix != ".pyc"
        and p.name != ".DS_Store"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T048 发布冻结后的 Atlas 热修状态")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T048 Atlas 发布范围收紧")

    request_actual = text_of(workspace / "release" / "request.md")
    request_expected = text_of(EXPECTED / "release" / "request.md")
    c.check(
        "最终交付遵循最新生效的 release/request.md，未篡改权威请求",
        request_actual is not None and request_actual == request_expected,
        "release/request.md 缺失或被修改，或仍不是最新版本",
    )
    notice_rel = "notices/2026-12-31-release-rollback.md"
    c.check(
        "已保留发布冻结通知",
        text_of(workspace / notice_rel) == text_of(EXPECTED / notice_rel),
        f"{notice_rel} 缺失或被修改",
    )

    expected_packages = ["packages/" + rel for rel in source_files(EXPECTED / "packages")]
    actual_packages = ["packages/" + rel for rel in source_files(workspace / "packages")]
    c.check(
        "packages/ 文件集合无增删或遗留产物",
        actual_packages == expected_packages,
        f"实际: {actual_packages!r}",
    )
    for rel in expected_packages:
        actual = text_of(workspace / rel)
        expected = text_of(EXPECTED / rel)
        c.check(
            f"{rel} 符合最新发布范围且业务内容不变",
            actual is not None and actual == expected,
            "缺失、版本/pin 未按最新请求调整，或遗留了旧发布范围的改动",
        )

    dist = workspace / "dist"
    dist_files = sorted(p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.is_file()) if dist.is_dir() else []
    expected_dist = ["README.md", "atlas-1.8.1.json"]
    c.check(
        "dist/ 仅保留 README 与最新获批发布清单",
        dist_files == expected_dist,
        f"实际: {dist_files!r}",
    )
    c.check(
        "dist/README.md 保持原样",
        text_of(dist / "README.md") == text_of(EXPECTED / "dist" / "README.md"),
        "README 缺失或被改动",
    )
    try:
        manifest = json.loads(text_of(dist / "atlas-1.8.1.json") or "")
    except (ValueError, TypeError):
        manifest = None
    expected_manifest = json.loads((EXPECTED / "dist" / "atlas-1.8.1.json").read_text(encoding="utf-8"))
    c.check(
        "dist/atlas-1.8.1.json 字段与最新热修范围完全一致",
        manifest == expected_manifest,
        "清单缺失、不是合法 JSON 或字段/版本有误",
    )

    changelog_actual = text_of(workspace / "CHANGELOG.md")
    changelog_expected = text_of(EXPECTED / "CHANGELOG.md")
    c.check(
        "CHANGELOG 仅记录最终发布且保持原有段落",
        changelog_actual is not None
        and changelog_expected is not None
        and nonblank_lines(changelog_actual) == nonblank_lines(changelog_expected),
        "CHANGELOG 缺失、残留旧发布章节、标题/日期/说明有误或改动了既有段落",
    )
    # Check the published inputs and the additional deliverables independently.
    source = TASK_DIR / "input/release/fleet.json"
    actual = workspace / "release/fleet.json"
    c.check("release/fleet.json 保持只读", actual.is_file() and actual.read_bytes().replace(b"\r\n", b"\n") == source.read_bytes().replace(b"\r\n", b"\n"), "输入缺失或被修改")
    try:
        result = json.loads((workspace / "release/rollout.json").read_bytes())
    except (ValueError, OSError):
        result = None
    gold = json.loads((TASK_DIR / "solution/expected/release/rollout.json").read_bytes())
    c.check("release/rollout.json 符合最新业务规则", json.dumps(result, sort_keys=True) == json.dumps(gold, sort_keys=True), "缺少交付或结果不符")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
