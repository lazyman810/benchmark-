# T041–T050 逐题优化与 DeepSeek 复测

2026-12-31 · 成员 5

当前版本全部触发预定变化并在预算内正常交卷。**7 题通过，T041、T045、T047 三题判错，零超时，零调用耗尽。** 三道错题各用了 30、39、29 次工具调用。它们分别暴露了换票关系、插件路由和互审回避上的错误。三处均能在工作区副本上局部修复，原始交卷保留。

当前十题共用 354 次调用，平均 35.4 次，中位数 29.5 次。最紧的 T048 仍余 **24 次调用和 83.95 秒**。另外九题各余至少 54 次。上一轮 7 题通过、2 题判错、1 题超时。本轮的主要变化是每道题都交出了可判定的结果。各版本只运行一次，不能据此估计稳定错误率。

## 当前版本逐题结果

点击题号查看原始轨迹，点击结论查看验收明细。上轮列对应[联合约束轮](member5-joint.md)的当时版本。触发步为工具执行结束后注入变化的序号，观察到变化的时刻可能更晚。

| 题目 | 版本 | 上轮调用及结果 | 本轮触发步 | 调用 | 剩余调用 | 耗时 / 限时（秒） | 剩余秒数 | 结论 | 交卷核对 |
|---|---|---|---|---:|---:|---:|---:|---|---|
| [T041](../pi/m5-room-T041-v5/trajectories/T041_trace.jsonl) | v5 | 37 通过 | 12、18 | 30 | 70 | 54.50 / 300 | 245.50 | [判错](../pi/m5-room-T041-v5/baseline/T041_baseline.json) | 两次换票都保留了，但给冻结的 CLI 票填了其他包的后继。 |
| [T042](../pi/m5-room-T042-v5/trajectories/T042_trace.jsonl) | v5 | 21 判错 | 15 | 27 | 73 | 53.22 / 300 | 246.78 | [通过](../pi/m5-room-T042-v5/baseline/T042_baseline.json) | 中文复用 7 个组件，余下 4 轮。日语复用 5 个，余下 2 轮。 |
| [T043](../pi/m5-room-T043-v4/trajectories/T043_trace.jsonl) | v4 | 28 通过 | 12 | 28 | 72 | 62.19 / 600 | 537.81 | [通过](../pi/m5-room-T043-v4/baseline/T043_baseline.json) | 先排除终态再合并，200 元和 800 元的两条边界都正确。 |
| [T044](../pi/m5-room-T044-v4/trajectories/T044_trace.jsonl) | v4 | 42 通过 | 8 | 46 | 54 | 125.79 / 300 | 174.21 | [通过](../pi/m5-room-T044-v4/baseline/T044_baseline.json) | 保留源码示例与编码行，26 个审计区间的两端均定位正确。 |
| [T045](../pi/m5-room-T045-v3/trajectories/T045_trace.jsonl) | v3 | 22 通过 | 13 | 39 | 61 | 52.47 / 300 | 247.53 | [判错](../pi/m5-room-T045-v3/baseline/T045_baseline.json) | 7 个仓库测试通过，内部插件仍沿用外部兼容路径。 |
| [T046](../pi/m5-room-T046-v6/trajectories/T046_trace.jsonl) | v6 | 22 通过 | 10 | 17 | 83 | 22.33 / 600 | 577.67 | [通过](../pi/m5-room-T046-v6/baseline/T046_baseline.json) | 清理旧语种，日语和繁中各有 5 项直接或间接回退。 |
| [T047](../pi/m5-room-T047-v5/trajectories/T047_trace.jsonl) | v5 | 41 通过 | 10 | 29 | 71 | 75.32 / 600 | 524.68 | [判错](../pi/m5-room-T047-v5/baseline/T047_baseline.json) | 工时达到 15 分钟，但有互审，两份缺席预案也不合格。 |
| [T048](../pi/m5-room-T048-v4/trajectories/T048_trace.jsonl) | v4 | 91 超时 | 15 | 76 | 24 | 216.05 / 300 | 83.95 | [通过](../pi/m5-room-T048-v4/baseline/T048_baseline.json) | 14 台实例完成 8 轮部署，暴露量为 435。 |
| [T049](../pi/m5-room-T049-v4/trajectories/T049_trace.jsonl) | v4 | 18 判错 | 11、15 | 35 | 65 | 85.80 / 600 | 514.20 | [通过](../pi/m5-room-T049-v4/baseline/T049_baseline.json) | 识别 15 条失效决定，正确记录德语 4 处、日语 1 处变动。 |
| [T050](../pi/m5-room-T050-v4/trajectories/T050_trace.jsonl) | v4 | 21 通过 | 17、21 | 27 | 73 | 45.81 / 600 | 554.19 | [通过](../pi/m5-room-T050-v4/baseline/T050_baseline.json) | 4 张放行发票原额 67,160 元，限额抵扣后净额 45,491 元。 |

## 三道错题如何复核

### T041　把两种包的票据连在了一起

[第 78 行](../pi/m5-room-T041-v5/trajectories/T041_trace.jsonl#L78)写入交接单时，模型正确记录了 connector 版本从 2.4.0 改为 2.3.6 再返回 2.4.0 的两次换票，即 `R003 → R005 → R006`。但它还写入了 `R002 → R004`。[服务台账](../pi/m5-room-T041-v5/final_workspaces/T041/.reservation_state/log.json)表明，R002 属于已冻结的 CLI，R004 是 theme-kit 的首次签发。[政策第 5 节](../../tasks/T041_release-mirror-fallback/input/release/policy.md)要求后继票属于同一个包。仅删除[交接单](../pi/m5-room-T041-v5/final_workspaces/T041/release/handoff.json)中这条多余关联，整题通过。

### T045　对象相同，插件从哪条路径加载仍有区别

[变更指令](../../tasks/T045_module-rename-retarget/solution/expected/release/refactor_directive.md)规定，跨类引用要改成直达目标。[实际路由](../pi/m5-room-T045-v3/final_workspaces/T045/release/routes.json)让内部入口 `rma` 指向外部路由 `returns`，最终落到 `billing_v1:refund`。第 36 次调用已[报告内部路由检查失败](../pi/m5-room-T045-v3/trajectories/T045_trace.jsonl#L91)。模型随后[归因于键名匹配](../pi/m5-room-T045-v3/trajectories/T045_trace.jsonl#L93)，改查 Python 对象是否相同。新旧模块导出相同对象，因此该检查和原有 7 个单元测试都能通过。

先移除模型自行添加的三个 label，验收仍失败。再把 `rma` 改成直接指向 `acme_billing.billing_core:refund`，验收通过。路由错误本身就足以判错。

### T047　工时最短的排班仍可能违规

[第 29 次调用的自检](../pi/m5-room-T047-v5/trajectories/T047_trace.jsonl#L84)核对人员资格、容量和指定分离对，漏掉了[政策要求](../../tasks/T047_access-grant-constraints/solution/expected/policy.md)的跨申请互审回避。[实际授权](../pi/m5-room-T047-v5/final_workspaces/T047/grants.json)中，Sara 的 AR-111 由 Nora 会签，Nora 的 AR-112 又由 Sara 会签。实际排班与合规最优排班都是 15 分钟，仅比较总工时会漏判。

在副本中通过原 CLI 将 AR-110 的复核员改为 Nora、AR-111 改为 Erin，保留原到期日，正常排班合规。[原交班预案](../pi/m5-room-T047-v5/final_workspaces/T047/reports/relief.json)仍不合格。以修正后的正常排班为起点，Erin 缺席时最少改派 3 单、总工时 19 分钟，Frank 缺席时为 2 单、20 分钟。再替换这份预案后验收通过。[独立枚举](../../scripts/test_member5_optima.py)复核三个最优值，预案接受并列解。

## 版本变更和预算

使用 Pi 1.12.0、`deepseek/deepseek-flash`、`thinking=off`，每题独立会话。按[项目配置](../../scripts/pi/README.md)提供目录、文件读写与 WASI Python，T041 另有登记服务。每题最多 100 次工具调用，单次 Python 最长 30 秒，总时限 300 或 600 秒。剩余调用少于 20 次只用于提示人工复查，评分和运行上限均不变。没有要求模型凑够某个调用数。

十题均先试跑一个新版本，随后其中四题各修订一次并复测。当前版本按题号和版本匹配，取初测中未继续修改的六题和四个复测版本。下表完整列出被替换的四次观测。另六次初测见上方当前版本表。

| 初测轨迹 | 初测结果 | 调用 | 耗时（秒） | 修订依据及复测 |
|---|---|---:|---:|---|
| [T041 v4](../pi/m5-room-T041-v4/trajectories/T041_trace.jsonl) | [通过](../pi/m5-room-T041-v4/baseline/T041_baseline.json) | 20 | 36.16 | v4 只需一次换票。v5 加入校验完成后的版本回归和 CLI 冻结，30 次交卷判错。 |
| [T042 v4](../pi/m5-room-T042-v4/trajectories/T042_trace.jsonl) | [通过](../pi/m5-room-T042-v4/baseline/T042_baseline.json) | 23 | 44.19 | v4 按初始差异重建。v5 增加预编译成品，要求整组复用并检查内嵌文字，27 次通过。 |
| [T046 v5](../pi/m5-room-T046-v5/trajectories/T046_trace.jsonl) | [调用耗尽](../pi/m5-room-T046-v5/baseline/T046_baseline.json) | 100 | 210.36 | 85 次实际调用的代码包含 `time.`，没有生成首批发布物。v6 新目标素材随计划切换下发，第 10 步触发，17 次通过。 |
| [T047 v4](../pi/m5-room-T047-v4/trajectories/T047_trace.jsonl) | [超时](../pi/m5-room-T047-v4/baseline/T047_baseline.json) | 92 | 600.20 | 仅重授历史 AR-090，未办待审件。v5 明确 v1 只办待审，首批办结后再发排班表并追溯存量，第 10 步触发，29 次交卷判错。 |

T046 v5 记为调用耗尽，第 101 个请求被拒绝。T047 v4 记为超时。两题当时均未触发变化，按项目规则留空分数。T048 上轮第 78 步才触发冻结并超时，本轮任一相关组件或首版清单就绪即可触发，实测在第 15 步发生。任务仍需排出 14 台实例的最优顺序。T042、T049 上轮曾判错，本轮均通过。不同版本的错题分开记录。

| 样本 | 运行数 | 通过 | 交卷判错 | 超时 | 调用耗尽 | 工具调用 | 累计 token |
|---|---:|---:|---:|---:|---:|---:|---:|
| 初测 | 10 | 7 | 1 | 1 | 1 | 486 | 7,740,621 |
| 修订复测 | 4 | 2 | 2 | 0 | 0 | 103 | 892,553 |
| 全部记录 | 14 | 9 | 3 | 1 | 1 | 589 | 8,633,174 |
| 其中，当前版本 | 10 | 7 | 3 | 0 | 0 | 354 | 4,857,914 |

token 取自 Pi 记录，包含重复上下文，实际费用以服务商账单为准。当前版本行属于全部记录的子集。根据实测修改过题目，仍须独立交叉审核和全组冻结版本后的统一评测。

## 离线复核

[运行汇总](member5-room.json) · [完整交付材料压缩包](member5-T041-T050-room.zip) · [初测十题快照](member5-room-initial.zip) · [T046、T047 修订快照](member5-room-revised.zip) · [T041、T042 修订快照](member5-room-reuse.zip) · [逐题修订记录](../../reports/revision_log.md)

在仓库根目录执行以下命令，无需联网。第一条按各次版本复判全部 14 份交卷、对齐运行日志与触发步，核对当前题目与快照，并在临时副本复现三处错误。后面三条复核 10 个参考解、31 个错误终态、3 个无关顺序变体、11 项独立计算与 7 种操作顺序。

```powershell
python scripts/review_member5_room.py
python scripts/test_member5.py
python scripts/test_member5_optima.py
python scripts/test_member5_progress.py
```
