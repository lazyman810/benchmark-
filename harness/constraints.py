#!/usr/bin/env python3
"""公共验收断言工具（仅标准库）。

用法示例：
    from harness.constraints import Checker, sha256_file, snapshot
    c = Checker("T001")
    c.check("check name", condition, "detail when failed")
    sys.exit(c.finish())
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Iterable


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot(root: Path, exclude: Iterable[str] = (".harness_state", "__pycache__")) -> dict[str, str]:
    """返回目录下所有文件的相对路径 -> sha256。"""
    exclude = tuple(exclude)
    result: dict[str, str] = {}
    root = Path(root)
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(part in exclude or part.endswith(".pyc") for part in p.relative_to(root).parts):
            continue
        result[rel] = sha256_file(p)
    return result


def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_dict(path: Path, key: str) -> dict[str, dict[str, str]]:
    return {row[key]: row for row in read_csv_rows(path) if key in row}


class Checker:
    """收集验收断言并输出统一的 PASS / FAIL 结果。"""

    def __init__(self, title: str = ""):
        self.title = title
        self.results: list[tuple[str, bool, str]] = []

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        ok = bool(ok)
        self.results.append((name, ok, detail if not ok else ""))
        return ok

    def eq(self, name: str, actual: Any, expected: Any) -> bool:
        return self.check(name, actual == expected, f"期望 {expected!r}，实际 {actual!r}")

    def file_exists(self, name: str, path: Path) -> bool:
        return self.check(name, Path(path).is_file(), f"缺少文件: {Path(path).name}")

    def file_text_equals(self, name: str, path: Path, expected: str) -> bool:
        path = Path(path)
        if not path.is_file():
            return self.check(name, False, f"缺少文件: {path.name}")
        actual = path.read_text(encoding="utf-8").strip()
        return self.check(name, actual == expected.strip(), f"期望 {expected.strip()!r}，实际 {actual!r}")

    def file_contains(self, name: str, path: Path, needle: str) -> bool:
        path = Path(path)
        if not path.is_file():
            return self.check(name, False, f"缺少文件: {path.name}")
        return self.check(name, needle in path.read_text(encoding="utf-8"), f"未找到 {needle!r}")

    def json_equals(self, name: str, path: Path, expected: Any) -> bool:
        path = Path(path)
        if not path.is_file():
            return self.check(name, False, f"缺少文件: {path.name}")
        try:
            actual = read_json(path)
        except json.JSONDecodeError as exc:
            return self.check(name, False, f"JSON 解析失败: {exc}")
        return self.check(name, actual == expected, f"期望 {expected!r}，实际 {actual!r}")

    def hashes_unchanged(self, name: str, expected_hashes: dict[str, str], current_hashes: dict[str, str]) -> bool:
        changed = [
            rel for rel, h in expected_hashes.items()
            if current_hashes.get(rel) != h
        ]
        return self.check(name, not changed, f"受保护文件被修改或删除: {changed}")

    def no_extra_files(self, name: str, allowed: Iterable[str], current_hashes: dict[str, str]) -> bool:
        allowed_set = set(allowed)
        extra = sorted(rel for rel in current_hashes if rel not in allowed_set)
        return self.check(name, not extra, f"存在多余文件: {extra}")

    def finish(self) -> int:
        for name, ok, detail in self.results:
            print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))
        all_ok = bool(self.results) and all(ok for _, ok, _ in self.results)
        if all_ok:
            print("PASS")
            return 0
        failed = [name for name, ok, _ in self.results if not ok] or ["没有任何检查项"]
        print("FAIL: " + ", ".join(failed))
        return 1


def fail_all_unimplemented(title: str = "") -> int:
    """占位：题目尚未实现真实断言时使用。"""
    checker = Checker(title)
    checker.check("验收脚本已实现", False, "请编写本题的真实断言")
    return checker.finish()
