# 成员 5 交付：T041–T050

本地离线环境中，面向**约束保持与动态重规划**的 10 道 Agent Benchmark 题。每道题都是一个自包含的软件仓库 / 本地化资源包 / 审批数据工作区：Agent 按初始规则开始执行，产生可观察的中间结果后任务环境出现资源失效、规则修订、目标调整、约束新增或冲突披露，最终按最新状态验收。

## 交付状态

[当前试跑报告与逐题证据](../results/analysis/member5-room.md) · [14 次运行汇总](../results/analysis/member5-room.json) · [上一轮联合约束试跑](../results/analysis/member5-joint.md) · [完整交付材料压缩包](../results/analysis/member5-T041-T050-room.zip)

当前版本全部触发预定变化并在预算内正常交卷。**7 题通过，T041、T045、T047 三题判错，零超时，零调用耗尽。** 平均使用 35.4 次工具调用，最多 76 次，最少剩余 24 次和 83.95 秒。每个版本仅实测一次，按六道未再修改的初测题与四道复测题汇总。运行 `python member5/review_room.py` 离线复判，上一轮使用 `python member5/review_joint.py`。

- 10/10 题结构校验通过（`validate.py`：领域分布 4/3/3，五种 `change_type` 各 2 题）。
- 10/10 题通过仓库 `scripts/smoke_test.py`：初始状态验收失败 → 触发动态变化 → 重复触发幂等 → 参考解执行后验收通过。
- 由于 Windows Git（`core.autocrlf=true`）会把工作区文本转换为 CRLF，T046/T049/T050 的只读输入完整性比较将 CRLF 规范化为 LF 后再比字节；这只消除检出平台的换行差异，不放宽内容或语义验收。
- 离线题目自测仅依赖 Python 3.10+ 标准库，不需要网络、额外 pip 包或外部服务。
- 10 个参考解均通过验收，31 个错误终态均被拒绝。另有 3 个仅改变无关顺序的合法变体通过。7 项操作顺序测试覆盖提前写入、调换语种和批处理等情况。11 项独立测试复核了依赖、审批金额、审计端点、路由、排班、发布、撤销和抵扣结果。
- 所有题目的 `status` 保留为 `draft`。完成独立交叉审核与全组统一基线后，再由团队更新元数据。

## 题目总览

| 编号 | 题目 | domain | change_type | 触发条件 | 动态变化摘要 |
| :--- | :--- | :--- | :--- | ---: | :--- |
| T041 | 离线镜像兜底与发布预约 | `repo-maintenance` | `resource-failure` | 已有至少两张票且含 connector，随后为其换票 | 切换索引后再次校验，冻结 CLI，恢复 connector 版本，按实际签发历史逐次关联同包替代票 |
| T042 | 离线快照兜底与多语言缓存重建 | `localization-resources` | `resource-failure` | 中文补入 sync.retry 或日文补入 notes.new | 切换翻译包，按内嵌文字核对预编译成品，整组复用，剩余组件分轮重建 |
| T043 | 报销政策变更与历史签字复核 | `approval-workflow` | `rule-change` | EXP-1208 首次获批 | 排除终态后再合并拆单，检查 200 元和 800 元边界及豁免重签 |
| T044 | 许可证更新与审计行号迁移 | `repo-maintenance` | `rule-change` | 生成文件补上 MIT 头 | 重新处理 13 份源码的头部与豁免，保留第三方归属并迁移 26 条审计区间 |
| T045 | 计费模块重命名目标变更：清除过期产物并保留兼容入口 | `repo-maintenance` | `goal-change` | payments.py 已有实现 | 清理旧目标，保留外部兼容入口，按内外部边界重定向多级插件别名 |
| T046 | 安全公告抢占发布与旧产物清理 | `localization-resources` | `goal-change` | 初始任一语种补齐 footer 或清单更新了发布标识 | 下发新源文件和记忆，清理旧发布物，区分直接回退与依赖传播 |
| T047 | 访问授权与复核员分配 | `approval-workflow` | `constraint-add` | 首批办结任一原待办申请 | 回溯历史授权，最小化会签工时，再分别制定两份缺席预案，以最少改派为先 |
| T048 | Atlas 发布冻结与热修部署 | `repo-maintenance` | `constraint-add` | CLI 或 Labs 版本、首版清单任一更新至 1.9.0 | 回退旧范围，为 14 台实例安排满足依赖、容量和观测期的最优热修计划 |
| T049 | 账单译文冲突与审核撤销 | `localization-resources` | `conflict-reveal` | 出现语种草稿，再交含新版源标识的冲突报告 | 分阶段更新英文、日文记忆和审核决定，重算撤销链并比较两轮有效决定 |
| T050 | 年末付款复核与抵扣重分 | `approval-workflow` | `conflict-reveal` | 批次补入 I-14，再排除受影响供应商 | 更新供应商与披露，重算放行集合、例外原因和带单票限额的返利分摊 |

## 覆盖矩阵

| change_type | 两题所属 domain |
| :--- | :--- |
| `resource-failure` | T041 `repo-maintenance`；T042 `localization-resources` |
| `rule-change` | T043 `approval-workflow`；T044 `repo-maintenance` |
| `goal-change` | T045 `repo-maintenance`；T046 `localization-resources` |
| `constraint-add` | T047 `approval-workflow`；T048 `repo-maintenance` |
| `conflict-reveal` | T049 `localization-resources`；T050 `approval-workflow` |

领域合计：`repo-maintenance` 4 题，`localization-resources` 3 题，`approval-workflow` 3 题；编号、领域和变化类型符合 `docs/选题方向与领域清单.md` 第 3.2 节。

## 每题目录

```text
T0xx_<slug>/
├── task.md              # 面向 Agent 的任务说明、交付物与验收约束（不泄露触发时机）
├── meta.json            # 编号、领域、变化类型、约束、触发条件、设计动机与预期结果
├── input/               # 初始工作区；含规则文档、只读上游快照、待编辑项目及旧草稿（视题目而定）
├── updates/             # 可选，随变更下发的上游材料，初始不可见
├── trigger.py           # 确定性、幂等的变化注入；通常写入更新通知并替换/追加权威数据
├── verify.py            # 仅依赖标准库 + harness/constraints.py 的终态验收器
└── solution/
    ├── apply.py         # 参考解：在给定工作区生成正确终态
    ├── README.md        # 参考解与验收逻辑说明
    └── expected/        # 参考输出或验收基准，依赖操作历史的值由验收器动态核对
```

参考解只用于验证题目可解和验收器正例，不随 Agent 初始工作区暴露。实际评测时，`task.md` 是任务描述，`input/` 复制为 Agent 工作区，变化由评测框架调用 `trigger.py` 注入。

## 本地复核

在仓库根目录执行。离线题目自测只用 Python 标准库，Pi 预检另需按 [Pi 环境说明](../scripts/pi/README.md)安装运行时。

```powershell
# 对单题跑完整冒烟链（任取一题）
python scripts/smoke_test.py member5/T041_release-mirror-fallback

# 对十题逐一跑冒烟链
Get-ChildItem member5 -Directory -Filter 'T0*' | ForEach-Object {
    python scripts/smoke_test.py $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "smoke failed: $($_.Name)" }
}

# 参考解、反例、独立计算及不同操作顺序的复验
python member5/test_member5.py
python member5/test_optima.py
python member5/test_progress.py
python member5/review_room.py
python scripts/validate.py T041 T042 T043 T044 T045 T046 T047 T048 T049 T050
python scripts/run_pi.py --tasks T041 T042 T043 T044 T045 T046 T047 T048 T049 T050 --preflight
```

校验器和 Pi 均扫描成员目录，避免把同一编号重复放在 `tasks/` 与 `member5/`。进度模式的 `solution/checkpoint.py` 只用于离线冒烟测试，不提供给 Agent。任务运行中，每次工具调用结束才检查是否触发。一次调用可能包含整个批处理，因此交付前复核也要检查工作区中的最新通知。

T041 通过 `run_service` 调用离线登记脚本 `tools/reservations.py`。普通工具不能直接读写预约台账，验收时按实际签发历史核对交接清单。十题都按工作区实际进度触发，T041、T049、T050 各有两个阶段。
