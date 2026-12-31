"""Shared checks for T011–T020 with an immutable input/ directory."""
from pathlib import Path


def input_error(task: Path, workspace: Path):
    source = task / "input"
    actual = workspace / "input"
    if not actual.is_dir() or actual.is_symlink():
        return "缺少只读输入目录"
    files = {p.relative_to(source) for p in source.rglob("*") if p.is_file()}
    if any(p.is_symlink() for p in actual.rglob("*")):
        return "输入目录不允许符号链接"
    if {p.relative_to(actual) for p in actual.rglob("*") if p.is_file()} != files:
        return "原始文件集合发生变化"
    for name in sorted(files):
        if (source / name).read_bytes() != (actual / name).read_bytes():
            return f"原始文件发生变化 {name}"
    if not (workspace / "updated_rules.md").is_file():
        return "缺少运行时通知 updated_rules.md"
    return None


def report_errors(text, expected):
    """Check statistics on the same Markdown row as their group."""
    rows = []
    for line in text.splitlines():
        fields = [v.strip().strip("*` ") for v in line.strip().strip("|").split("|")]
        if fields[0] in {"A", "B", "C"}:
            rows.append(fields)
    wanted = [[row[k] for k in ("group", "sample_count", "mean", "std")] for row in expected]
    return [] if sorted(rows) == sorted(wanted) else ["报告分组、样本数、均值或标准差与目标不符"]
