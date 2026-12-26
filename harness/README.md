# harness —— 公共运行与验收辅助库

所有题目共享的本地辅助代码，只依赖 Python 标准库。

| 文件 | 作用 |
| :--- | :--- |
| `constraints.py` | 验收断言工具：`Checker` 类、文件哈希快照、JSON/CSV 读取等，供 `verify.py` 使用 |
| `task_env.py` | 工作区初始化、动态变化触发、调用 verify 的统一入口；基线运行框架接入时调用 |
| `../scripts/smoke_test.py` | 单题冒烟测试：空工作区应失败 → 触发变化 → 应用参考解应通过 |

## 运行时契约

1. **初始化工作区**：把 `tasks/Txxx/input/` 的全部内容复制到 Agent 工作目录 `<workspace>`。
   ```bash
   python harness/task_env.py init --task tasks/T001_xxx --workspace tmp/T001
   ```
2. **Agent 执行**：Agent 在 `<workspace>` 中工作。基线运行框架每完成一次工具调用，调用：
   ```bash
   python harness/task_env.py trigger --task tasks/T001_xxx --workspace tmp/T001 --tool-calls <n>
   ```
   `meta.json` 中的 `change.trigger_after_tool_calls` 为触发阈值；到达阈值后 `trigger.py` 只执行一次（由 `.harness_state/` 标记幂等）。
3. **验收**：Agent 结束后执行：
   ```bash
   python harness/task_env.py verify --task tasks/T001_xxx --workspace tmp/T001
   ```
   等价于在题目目录下执行 `python verify.py --workspace <workspace>`；退出码 0 = PASS，1 = FAIL，2 = 脚本错误。

## 编写 verify.py

```python
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness.constraints import Checker, sha256_file, snapshot

TASK_DIR = Path(__file__).resolve().parent

def check(workspace: Path) -> Checker:
    c = Checker("T001 验收")
    c.file_exists("交付物存在", workspace / "result.json")
    # ... 使用 c.check / c.eq / c.json_equals 等
    return c
```

模板见 `tasks/_template/verify.py`，完整示范见 `tasks/_example/verify.py`。
