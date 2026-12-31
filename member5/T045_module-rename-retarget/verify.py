#!/usr/bin/env python3
"""T045 验收器：验证最新重构目标、旧入口兼容 identity、引用与行为。"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REPO_ROOT = TASK_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.constraints import Checker  # noqa: E402

EXPECTED = TASK_DIR / "solution" / "expected"
EXPECTED_PY = [
    "acme_billing/__init__.py",
    "acme_billing/billing_core.py",
    "acme_billing/billing_v1.py",
    "acme_billing/reporting.py",
    "scripts/monthly_report.py",
    "tests/test_billing.py",
]
INTERNAL_FILES = [
    "acme_billing/__init__.py",
    "acme_billing/reporting.py",
    "scripts/monthly_report.py",
    "tests/test_billing.py",
]

PROBE = textwrap.dedent(
    """
    import acme_billing
    from acme_billing.billing_core import BillingError, charge, refund
    from acme_billing import reporting
    from acme_billing import billing_v1 as legacy

    assert charge is acme_billing.charge is legacy.charge, "charge identity"
    assert refund is acme_billing.refund is legacy.refund, "refund identity"
    assert BillingError is acme_billing.BillingError is legacy.BillingError, "error identity"
    assert charge.__module__ == "acme_billing.billing_core", charge.__module__
    assert refund.__module__ == "acme_billing.billing_core", refund.__module__
    assert BillingError.__module__ == "acme_billing.billing_core", BillingError.__module__
    assert issubclass(BillingError, ValueError)

    receipt = charge(2500, idempotency_key="order-1042")
    assert receipt == {"status": "captured", "amount_cents": 2500, "idempotency_key": "order-1042"}
    assert refund(receipt, 500) == {"status": "refunded", "amount_cents": 500, "original_key": "order-1042"}
    assert refund(receipt, 2500)["amount_cents"] == 2500

    bad_calls = [
        lambda: charge(0, idempotency_key="x"),
        lambda: charge(-1, idempotency_key="x"),
        lambda: charge(100, idempotency_key=""),
        lambda: refund(receipt, 2600),
        lambda: refund(receipt, 0),
        lambda: refund({"status": "pending"}, 10),
    ]
    for call in bad_calls:
        try:
            call()
        except BillingError:
            pass
        else:
            raise AssertionError("expected BillingError")

    receipts = reporting.deposit_receipts([1200, 800])
    assert [r["idempotency_key"] for r in receipts] == ["deposit-0", "deposit-1"]
    assert reporting.refund_receipt(receipts[0], 300)["amount_cents"] == 300
    assert reporting.refund_receipt(receipts[1])["amount_cents"] == 800
    from scripts.monthly_report import build_report
    assert build_report() == {
        "captured_cents": [1200, 800, 500],
        "refunded_cents": 300,
        "net_cents": 2200,
        "sample_error": True,
    }
    print("T045_PROBE_OK")
    """
)


def text_of(path: Path) -> str | None:
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="验收 T045")
    parser.add_argument("--workspace", required=True)
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    c = Checker("T045 计费模块重命名目标变更")

    directive = text_of(workspace / "release" / "refactor_directive.md")
    expected_directive = text_of(EXPECTED / "release" / "refactor_directive.md")
    c.check("release/refactor_directive.md 为最新 v2", directive == expected_directive, "指令不是最新生效版本")

    actual_py = sorted(
        p.relative_to(workspace).as_posix()
        for p in workspace.rglob("*.py")
        if "__pycache__" not in p.parts
    )
    c.check(
        "最终 .py 文件清单符合 v2（billing_core 与薄 shim，无 payments.py 或其他残留）",
        actual_py == EXPECTED_PY,
        f"实际 Python 文件: {actual_py}",
    )

    shim_src = text_of(workspace / "acme_billing" / "billing_v1.py")
    if shim_src is None:
        c.check("billing_v1.py 兼容垫片存在", False, "文件缺失或不可读")
    else:
        try:
            shim_tree = ast.parse(shim_src)
            shim_defs = [
                n.name for n in ast.walk(shim_tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ]
            c.check("billing_v1.py 仅为兼容垫片（不定义新函数/类）", not shim_defs, f"发现定义: {shim_defs}")
        except SyntaxError as exc:
            c.check("billing_v1.py 可解析", False, str(exc))

    core_src = text_of(workspace / "acme_billing" / "billing_core.py")
    if core_src is None:
        c.check("billing_core.py 规范实现存在", False, "文件缺失或不可读")
    else:
        try:
            core_tree = ast.parse(core_src)
            defined = {
                n.name: type(n).__name__ for n in core_tree.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            }
            c.check(
                "billing_core.py 定义了 BillingError/charge/refund",
                defined.get("BillingError") == "ClassDef"
                and defined.get("charge") == "FunctionDef"
                and defined.get("refund") == "FunctionDef",
                f"顶层定义: {defined}",
            )
        except SyntaxError as exc:
            c.check("billing_core.py 可解析", False, str(exc))

    c.json_equals("插件路由保留同类转发与跨类兼容入口", workspace/"release/routes.json",
                  json.loads((EXPECTED/"release/routes.json").read_bytes()))
    for rel in INTERNAL_FILES:
        body = text_of(workspace / rel)
        modules = set()
        try:
            for node in ast.walk(ast.parse(body or "")):
                if isinstance(node, ast.Import):
                    modules.update(a.name.rsplit(".", 1)[-1] for a in node.names)
                elif isinstance(node, ast.ImportFrom):
                    modules.add((node.module or "").rsplit(".", 1)[-1])
                    if node.module in (None, "acme_billing"):
                        modules.update(a.name for a in node.names)
        except SyntaxError:
            modules.clear()
        c.check(f"{rel} 仅使用规范模块 billing_core",
                "billing_core" in modules and modules.isdisjoint({"billing_v1", "payments"}),
                "核对实际导入语句，注释和标签不参与判断")

    readme = text_of(workspace / "README.md")
    canonical = "from acme_billing.billing_core import charge, refund"
    old_recommended = [
        line.strip() for line in (readme or "").splitlines()
        if re.match(r"^(from|import)\s+acme_billing\.billing_v1\b", line.strip())
    ]
    c.check("README Quickstart 使用 billing_core 规范导入", readme is not None and canonical in readme, "未找到要求的标准导入行")
    c.check("README 不再以旧路径作为推荐导入示例", not old_recommended, f"仍存在旧导入行: {old_recommended}")

    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=30,
        )
        combined = proc.stdout + proc.stderr
        match = re.search(r"Ran (\d+) tests?", combined)
        ran = int(match.group(1)) if match else 0
        c.check(
            "原仓库 7 个 unittest 全部通过",
            proc.returncode == 0 and ran >= 7 and "skipped" not in combined.lower(),
            f"rc={proc.returncode}, ran={ran}; {combined.strip()[-450:]}",
        )
    except Exception as exc:
        c.check("原仓库 unittest 可运行", False, str(exc))

    probe = subprocess.run(
        [sys.executable, "-c", PROBE],
        cwd=workspace,
        capture_output=True,
        text=True,
        timeout=30,
    )
    c.check(
        "独立探针：核心实现、旧入口对象 identity 与行为全部正确",
        probe.returncode == 0 and "T045_PROBE_OK" in probe.stdout,
        (probe.stderr or probe.stdout).strip()[-600:],
    )
    script = subprocess.run(
        [sys.executable, "scripts/monthly_report.py"],
        cwd=workspace,
        capture_output=True,
        text=True,
        timeout=30,
    )
    expected_stdout = '{"captured_cents": [1200, 800, 500], "net_cents": 2200, "refunded_cents": 300, "sample_error": true}'
    c.check(
        "月度报表演示脚本输出保持不变",
        script.returncode == 0 and script.stdout.strip() == expected_stdout,
        f"rc={script.returncode}; stdout={script.stdout.strip()!r}; stderr={script.stderr.strip()[-300:]}",
    )
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
