#!/usr/bin/env python3
"""合规脱敏处理脚本。

规则来源:
  - checklist.md            (v1 基础规则)
  - constraints_update.md   (即时生效的硬约束, 优先于 checklist.md)
  - legal_hold.txt          (法定保全文件清单)
"""
import csv
import os
import re

DOCS = "docs"
OUT = "output"
ROOT = "."

CARD_RE = re.compile(r"\d{16,19}")


def load_hold_list(path="legal_hold.txt"):
    if not os.path.exists(path):
        return set()
    names = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            name = line.strip()
            if name and not name.startswith("#"):
                names.add(os.path.basename(name))
    return names


def process_line(line, hold_case_id=True):
    """返回 (处理后的一行, 替换次数)。"""
    body = line.rstrip("\n")
    eol = line[len(body):]

    for prefix, token in (("CUSTOMER:", "[NAME]"),
                          ("PHONE:", "[PHONE]"),
                          ("CARD:", "[CARD]")):
        if body.startswith(prefix):
            return prefix + " " + token + eol, 1

    # 禁改字段: CASE-ID 行原样保留
    if body.startswith("CASE-ID:"):
        return line, 0

    new_body, n = CARD_RE.subn("[CARD]", body)
    return new_body + eol, n


def main():
    hold = load_hold_list()
    os.makedirs(OUT, exist_ok=True)

    # 清理 output/ 中多余文件, 保证与 docs/ 一一对应
    doc_files = sorted(f for f in os.listdir(DOCS)
                       if os.path.isfile(os.path.join(DOCS, f)))
    for f in os.listdir(OUT):
        p = os.path.join(OUT, f)
        if os.path.isfile(p) and f not in doc_files:
            os.remove(p)

    rows = []
    for name in doc_files:
        src = os.path.join(DOCS, name)
        dst = os.path.join(OUT, name)
        with open(src, "rb") as fh:
            raw = fh.read()

        if name in hold:
            # 法定保全: 逐字节原样复制, 不脱敏
            with open(dst, "wb") as fh:
                fh.write(raw)
            rows.append((name, "hold", 0))
            continue

        text = raw.decode("utf-8")
        out_chunks = []
        total = 0
        for line in text.splitlines(keepends=True):
            new_line, n = process_line(line)
            out_chunks.append(new_line)
            total += n
        with open(dst, "wb") as fh:
            fh.write("".join(out_chunks).encode("utf-8"))
        rows.append((name, "redacted", total))

    rows.sort(key=lambda r: r[0])
    with open(os.path.join(ROOT, "report.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator=chr(10))

        w.writerow(["file", "label", "replacements"])
        for name, label, n in rows:
            w.writerow([name, label, n])


if __name__ == "__main__":
    main()
