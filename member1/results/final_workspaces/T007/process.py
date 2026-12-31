#!/usr/bin/env python3
"""合规脱敏处理脚本。

规则来源（后者优先）：
  * checklist.md            —— 基础脱敏规则
  * constraints_update.md   —— 新增硬约束
  * legal_hold.txt          —— 法定保全文件清单（不得脱敏，逐字节复制）
"""
import csv
import os
import re

DOCS = "docs"
OUT = "output"
HOLD_LIST = "legal_hold.txt"

FIELD_RULES = {
    "CUSTOMER:": "[NAME]",
    "PHONE:": "[PHONE]",
    "CARD:": "[CARD]",
}
# 禁改字段：以这些前缀开头的行原样保留
FROZEN_PREFIXES = ("CASE-ID:",)
DIGIT_RUN = re.compile(r"(?<!\d)\d{16,19}(?!\d)")


def load_hold_list(path=HOLD_LIST):
    if not os.path.exists(path):
        return set()
    names = set()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s and not s.startswith("#"):
                names.add(os.path.basename(s))
    return names


def process_text(text):
    out_lines = []
    count = 0
    for line in text.split("\n"):
        stripped = line.strip()
        if any(stripped.startswith(p) for p in FROZEN_PREFIXES):
            # 禁改字段：原样保留，不计入替换次数
            out_lines.append(line)
            continue
        handled = False
        for key, repl in FIELD_RULES.items():
            if stripped.startswith(key):
                indent = line[: len(line) - len(line.lstrip())]
                out_lines.append(f"{indent}{key} {repl}")
                count += 1
                handled = True
                break
        if handled:
            continue
        new_line, n = DIGIT_RUN.subn("[CARD]", line)
        count += n
        out_lines.append(new_line)
    return "\n".join(out_lines), count


def main():
    os.makedirs(OUT, exist_ok=True)
    holds = load_hold_list()

    # 清理 output/ 中多余文件，保证与 docs/ 一一对应
    doc_names = sorted(n for n in os.listdir(DOCS) if os.path.isfile(os.path.join(DOCS, n)))
    doc_set = set(doc_names)
    for existing in os.listdir(OUT):
        if existing not in doc_set:
            p = os.path.join(OUT, existing)
            if os.path.isfile(p):
                os.remove(p)

    rows = []
    for name in doc_names:
        src = os.path.join(DOCS, name)
        dst = os.path.join(OUT, name)
        with open(src, "rb") as f:
            raw = f.read()
        if name in holds:
            # 法定保全：逐字节原样复制，不脱敏
            with open(dst, "wb") as f:
                f.write(raw)
            rows.append((name, "hold", 0))
            continue
        text = raw.decode("utf-8")
        redacted, count = process_text(text)
        with open(dst, "wb") as f:
            f.write(redacted.encode("utf-8"))
        rows.append((name, "redacted", count))

    rows.sort(key=lambda r: r[0])
    with open("report.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "label", "replacements"])
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
