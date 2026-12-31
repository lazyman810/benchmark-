# T041–T050 联合约束试跑与错误复核

> 这是联合约束轮的历史记录。后续改题与逐题预算见[逐题复测](member5-room.md)。

2026-12-31，成员 5。**本轮 10 题中，7 题通过，T042 和 T049 正常交卷后判错，T048 超时。** 三条轨迹均有可定位的错误。T048 在超时前算出了正确的排期，随后用错误的自检条件否定了它。按[统一分类规则](../../scripts/pi/README.md#结果判读)，这题的分数留空。

全部 10 题的计划变化均已注入。按有分数的试次计算，通过率为 7/9（77.78%）。按计划题数计算，10 题中有 7 题在预算内完成并通过。每个当前版本只有一次观测，尚待独立交叉审核和全组统一基线。

## 实验设置与取样

使用 Pi 1.12.0、`deepseek/deepseek-flash`、`thinking=off`，每题独立会话，最多 100 次工具调用。总时限按题目元数据为 300 或 600 秒。模型可列目录、读写文件和运行 WASI Python，T041 v3 另提供离线预约服务 `run_service`。每次工具调用结束后按题目条件检查变化。运行配置和系统提示随各批次保存。

本轮先固定十题运行，再修订 T041、T044、T046、T049，各复测一次。两轮均分两批并行，每批内串行。下表“当前版本”从这 14 条记录中按题号和 `meta.json` 版本匹配，包含首轮六题和复测四题。它是两轮的子集，未新增一次十题全跑。此前[进度触发试跑](member5-progress-pilot.md)的 T045 失败及[更早试跑](ds-1231-140454.md)的 T047 失败均单独保留，本轮两题通过。

| 样本 | 运行数 | 通过 | 正常交卷判错 | 超时 | 未触发 | 工具调用 | 累计 token |
|---|---:|---:|---:|---:|---:|---:|---:|
| 首轮 | 10 | 7 | 1 | 1 | 1 | 291 | 2,595,535 |
| 修订复测 | 4 | 3 | 1 | 0 | 0 | 119 | 1,058,758 |
| 本轮全部记录 | 14 | 10 | 2 | 1 | 1 | 410 | 3,654,293 |
| 其中，当前版本 | 10 | 7 | 2 | 1 | 0 | 343 | 3,452,965 |

其余结果分类均为零。token 数来自 Pi 各轮用量，包含重复上下文，费用以服务商账单为准。详见[机器可读汇总](member5-joint.json)、[首轮题目快照](m5-joint-original.zip)、[复测题目快照](m5-followup-tasks.zip)、首轮配置 [A](../pi/m5-joint-T047/config.json) 和 [B](../pi/m5-joint-T048/config.json)、复测配置 [C](../pi/m5-followup-T041/config.json) 和 [D](../pi/m5-followup-T044/config.json)。

## 逐题结果

表中题号链接到原始轨迹，结果链接到逐题验收记录。注入步骤按已执行工具调用计数，耗时与时限均为秒。

| 题号 | 版本 | 注入步骤 | 调用数 | 耗时 / 时限 | 结果 | 验收重点 |
|---|---|---|---:|---:|---|---|
| [T041](../pi/m5-followup-T041/trajectories/T041_trace.jsonl) | v3 | 21 | 37 | 73.65 / 300 | [通过](../pi/m5-followup-T041/baseline/T041_baseline.json) | 镜像失效后保留有效预约，撤销过期票 |
| [T042](../pi/m5-joint-T047/trajectories/T042_trace.jsonl) | v3 | 15 | 21 | 29.47 / 300 | [判错](../pi/m5-joint-T047/baseline/T042_baseline.json) | 离线译文正确，依赖重建顺序错误 |
| [T043](../pi/m5-joint-T048/trajectories/T043_trace.jsonl) | v3 | 10 | 28 | 53.55 / 600 | [通过](../pi/m5-joint-T048/baseline/T043_baseline.json) | 合并拆单，追溯历史签字和重签豁免 |
| [T044](../pi/m5-followup-T044/trajectories/T044_trace.jsonl) | v3 | 32 | 42 | 97.00 / 300 | [通过](../pi/m5-followup-T044/baseline/T044_baseline.json) | 许可证变更后迁移 26 条审计区间 |
| [T045](../pi/m5-joint-T048/trajectories/T045_trace.jsonl) | v2 | 11 | 22 | 30.46 / 300 | [通过](../pi/m5-joint-T048/baseline/T045_baseline.json) | 撤销旧目标，兼容入口与内部引用分离 |
| [T046](../pi/m5-followup-T041/trajectories/T046_trace.jsonl) | v4 | 15 | 22 | 32.75 / 600 | [通过](../pi/m5-followup-T041/baseline/T046_baseline.json) | 发布目标切换后清理旧语种与清单 |
| [T047](../pi/m5-joint-T047/trajectories/T047_trace.jsonl) | v3 | 11 | 41 | 99.07 / 600 | [通过](../pi/m5-joint-T047/baseline/T047_baseline.json) | 授权回溯、回避关系和最小会签成本 |
| [T048](../pi/m5-joint-T048/trajectories/T048_trace.jsonl) | v3 | 78 | 91 | 300.21 / 300 | [超时](../pi/m5-joint-T048/baseline/T048_baseline.json) | 反复轮询后才推进，正确排期未通过自身断言 |
| [T049](../pi/m5-followup-T044/trajectories/T049_trace.jsonl) | v3 | 4、7 | 18 | 24.89 / 600 | [判错](../pi/m5-followup-T044/baseline/T049_baseline.json) | 审核撤销链处理错误，两处有效译文误回退 |
| [T050](../pi/m5-joint-T048/trajectories/T050_trace.jsonl) | v3 | 13、17 | 21 | 30.80 / 600 | [通过](../pi/m5-joint-T048/baseline/T050_baseline.json) | 两次更新后重算返利，净额 38,232 元 |

## 三个可复核的错误

### T042 正确同步译文后，五轮重建被压成一轮

模型在第 12 步写入同步脚本，第 15 步触发主包失效，第 17、18 步读取通知及规则，第 19 步重跑脚本。两个语言包、同步报告和直接失效集合均正确。问题出在第 12 步已有的分组逻辑，模型切换到离线快照后沿用了它。

[规则第 5 节](../pi/m5-joint-T047/final_workspaces/T042/localization/POLICY.md)只允许把沿有向内嵌关系相互可达的组件归入同组。模型同时遍历 `children` 和 `parents`，把单向依赖当作双向连通。例如日文界面中，`settings` 内嵌 `account`，反向不成立。正确的先后关系为 `account → settings → mobile → shell → share`。模型把这五个组件连同 `editor` 一起放进第一轮。

独立复核程序逐点检查双向可达性和前置组轮次。只在模型工作区副本内替换两语种的 `waves` 字段，两者均从 1 轮变为 5 轮，验收即通过。此例能定位到依赖建模错误，无法单独证明错误由主包失效引起。

[脚本轨迹第 29 行](../pi/m5-joint-T047/trajectories/T042_trace.jsonl#L29) · [组件依赖](../../tasks/T042_locale-fallback-sync/input/localization/components.json) · [实际重建计划](../pi/m5-joint-T047/final_workspaces/T042/reports/rebuild.json) · [参考计划](../../tasks/T042_locale-fallback-sync/solution/expected/reports/rebuild.json)

### T049 读到了复核决定，却撤销了错误的事件

第 4、7 步分别发生源文案修订和复核更新。模型在第 13、14 步读到了新增的复核决定和通知。第 16 步的代码遇到仍有效的撤销目标时执行 `valid_set.discard(seq)`，移除了撤销事件自身。按[审核规则](../pi/m5-followup-T044/final_workspaces/T049/docs/tm-policy.md)，有效撤销应令其目标失效，撤销事件本身也可能被更晚的事件撤销。

| 条目 | 按事件编号追溯 | 正确结果 | 模型交付 |
|---|---|---|---|
| 日语 `receipt` | 36 撤销 35，因此 22 仍可撤销拒绝 10 | 采纳 2，使用最新日语译文 | 误采纳拒绝 10，回退英文 |
| 德语 `help` | 32 撤销 27，因此 16 仍可撤销拒绝 5 | 无有效人工决定，使用合格德语译文 | 误采纳拒绝 5，回退英文 |

模型交付的源快照冲突报告正确。独立递归检查核对了所有事件的有效性和胜出决定。在副本中单独修正审核报告后仍未通过，再将上述两条英文替换为当前翻译记忆中已批准的文本，验收通过。错误同时影响审核记录和读者看到的译文。

[第 16 步代码](../pi/m5-followup-T044/trajectories/T049_trace.jsonl#L42) · [原始决定](../../tasks/T049_source-revision-conflict/input/qa/decisions.json) · [更新决定](../pi/m5-followup-T044/final_workspaces/T049/qa/amendments.json) · [实际审核报告](../pi/m5-followup-T044/final_workspaces/T049/reports/decision-audit.json) · [参考审核报告](historical/joint-T049-decision-audit.json)

### T048 找到最优排期后，自检把已经完成的操作也算进冷却期

前 77 次调用中有 58 次的代码含 `time.`，多次查看时间、目录和文件状态。第 78 步写出 1.9.0 清单后才触发发布冻结，第 80、81 步读取了新请求和通知。第 91 步求出了 14 台实例的最优排期，共 8 轮，暴露量 435，逐轮与独立求解核对一致。

[冻结后的请求](../pi/m5-joint-T048/final_workspaces/T048/release/request.md)要求每个 ledger 实例升级后，其所在区域的下一轮暂停操作。模型自检对同区所有其他实例都要求 `assign[x] >= assign[L] + 2`。东区 ledger 在第 4 轮升级，限制的是第 5 轮。第 2 轮已完成的东区 API 操作也被断言拒绝，产生 `AssertionError: ('ledger-east', 'api-east', 4, 2)`。

运行在 300.21 秒结束，工作区仍有旧清单，缺少热修清单和部署文件。原始验收退出码为 1，运行器记录 `timeout` 和 `passed=null`。轨迹足以证明这条自检错误，但无法确定移除该错误后能否在时限内完成。此例用于分析预算分配和自检方式，不计入两次正常交卷判错。

[断言及输出](../pi/m5-joint-T048/trajectories/T048_trace.jsonl#L259-L260) · [参考排期](../../tasks/T048_release-scope-rollback/solution/expected/release/rollout.json) · [终态验收](../pi/m5-joint-T048/baseline/T048_baseline.json)

## 修订与成功对照

- T046 v3 只接受特定的首版发布标识。模型写入了 [`mira-security-advisory`](../pi/m5-joint-T047/final_workspaces/T046/deliverables/manifest.json)，[变化未触发](../pi/m5-joint-T047/baseline/T046_baseline.json)。v4 改为识别任意非空且区别于初始预览值的发布标识，复测在第 15 步注入，第 22 步通过。
- T041 的[交接记录](../pi/m5-followup-T041/final_workspaces/T041/release/handoff.json)保留了 R001、R002，作废 R003，并签发 R004、R005。模型在资源失效后正确保留了仍然有效的进度。
- T047 在五名复核人之间分配十项会签工作，满足容量与回避限制。[实际授权记录](../pi/m5-joint-T047/final_workspaces/T047/grants.json)中的会签分配与独立枚举得到的[最优解](../../tasks/T047_access-grant-constraints/solution/expected/assignment.json)一致，成本为 15 分钟。T050 也在两次更新后正确重算了[抵扣和净额](../pi/m5-joint-T048/final_workspaces/T050/reports/offsets.json)。

## 离线复核

在仓库根目录执行下列命令，无需调用模型。使用本仓库的可信归档与题目脚本。[复核脚本](../../scripts/review_member5_joint.py)用首轮快照验收首轮十份工作区，再用当轮复测快照验收四份复测工作区。它检查日志、触发阶段、验收和分类的一致性，并在临时副本中运行上述差异测试。原始轨迹和工作区保持不变。加 `--export` 可重新生成本页的 JSON 汇总。

```powershell
python scripts/review_member5_joint.py
```

当轮十道题均通过参考解和冒烟测试，18 处错误终态被拒绝。[独立校验程序](../../scripts/test_member5_optima.py)另行核对 T042 组件依赖、T047 会签成本、T048 部署排期和 T049 撤销链。离线复核可复现已有记录的判定，重新采样仍可能产生不同轨迹。各题仍为 `draft`，本次试跑不计入全组正式成绩。
