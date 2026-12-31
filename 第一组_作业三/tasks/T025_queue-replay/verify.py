import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parents[1]))

from harness.ops_tasks import verify, result, require, same



def check(w, inv, live):
    out = result(w / "batch.json")
    rows = out["entries"]
    end = inv["checkpoint"] | live["target"]
    desired = dict.fromkeys(inv["posted"])
    amounts = {}
    for key, queue, pos, acct, amount in result(w / "journal.json"):
        amounts.setdefault(key, (acct, amount))
        if inv["checkpoint"][queue] < pos <= end[queue]:
            desired[key] = None
    for key in live["void"]:
        desired.pop(key, None)

    active = dict.fromkeys(inv["posted"])
    for op in live["committed"]:
        if op.startswith("rev/"):
            del active[op[4:]]
        else:
            active[op] = None
    undo = ["rev/"+k for k in reversed(active) if k not in desired]
    redo = [k for k in desired if k not in active]
    ops = live["committed"] + undo + redo
    require(isinstance(rows, list) and len(rows) == len(ops), "已提交历史或补偿数量")
    balances = inv["balances"].copy()
    for idx, (row, op) in enumerate(zip(rows, ops), 1):
        acct, value = amounts[op.split("/")[-1]]
        balances[acct] += -value if op.startswith("rev/") else value
        same(row, [op, acct, balances[acct]], f"第 {idx} 笔顺序或余额")
    same(out, dict(entries=rows, balances=balances, checkpoint=end), "对账")


if __name__ == "__main__":
    sys.exit(verify(TASK, check))
