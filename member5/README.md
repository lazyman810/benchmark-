# 成员 5 交付：T041–T050

本地离线环境中，面向**约束保持与动态重规划**的 10 道 Agent Benchmark 题。每道题都是一个自包含的软件仓库 / 本地化资源包 / 审批数据工作区：Agent 按初始规则开始执行，工具调用达到阈值后任务环境出现资源失效、规则修订、目标调整、约束新增或冲突披露，最终按最新状态验收。

## 交付状态

- 10/10 题结构校验通过（`validate.py`：领域分布 4/3/3，五种 `change_type` 各 2 题）。
- 10/10 题通过仓库 `scripts/smoke_test.py`：初始状态验收失败 → 触发动态变化 → 重复触发幂等 → 参考解执行后验收通过。
- 已 rebase 到远端 `origin/main` 的 `5b21d0f`，并在更新后的公共 harness 与 schema 下复测通过。由于 Windows Git（`core.autocrlf=true`）会把工作区文本转换为 CRLF，T046/T049/T050 的只读输入完整性比较将 CRLF 规范化为 LF 后再比字节；这只消除检出平台的换行差异，不放宽内容或语义验收。
- 运行仅依赖 Python 3.10+ 标准库，不需要网络、额外 pip 包或外部服务。
- `meta.json` 的 `status` 仍为 `draft`：本地自测、交叉审核与课程指定模型的基线测试是不同环节；交叉审核和基线结果待团队后续回填，未在此处虚填通过率。

## 题目总览

| 编号 | 题目 | domain | change_type | 触发阈值 | 动态变化摘要 |
| :--- | :--- | :--- | :--- | ---: | :--- |
| T041 | 离线镜像兜底：批量同步发布版本与记录 | `repo-maintenance` | `resource-failure` | 2 | 主发布索引失效，按离线校验索引重算 active 包与版本并写发布记录 |
| T042 | 离线快照兜底：重建多语言资源包与同步报告 | `localization-resources` | `resource-failure` | 2 | 主翻译包失效，改以离线已验证快照同步语言资源与差异报告 |
| T043 | 报销审批阈值修订：追溯复核未付款申请 | `approval-workflow` | `rule-change` | 2 | 审批阈值收紧，对未付款申请（含旧规则已批准者）按新角色要求复核 |
| T044 | 许可证头规范修订：为 Python 仓库批量补头并追溯合规 | `repo-maintenance` | `rule-change` | 2 | 许可证规范从 v1 改为 v2，替换旧头并剥离新增豁免目录中已被加上的头 |
| T045 | 计费模块重命名目标变更：清除过期产物并保留兼容入口 | `repo-maintenance` | `goal-change` | 2 | 目标模块名改变，清除 v1 产物并为外部旧导入保留兼容垫片 |
| T046 | 安全公告抢占发布：本地化目标切换与旧产物清理 | `localization-resources` | `goal-change` | 2 | 原发布计划取消，语种/源文件/manifest 改为安全公告目标，清理旧目标产物并按翻译记忆回退 |
| T047 | 访问授权追加约束：权限时限、双人会签与承包商回避 | `approval-workflow` | `constraint-add` | 2 | 新增授权时限、敏感资源双人会签与承包商回避，回溯超期/缺签的历史授权 |
| T048 | Atlas 发布冻结约束新增：回退 1.9.0 扩围并交付最小安全热修 | `repo-maintenance` | `constraint-add` | 2 | 新增发布冻结，回退不允许的扩围并只交付核心与安全组件热修及配套清单/变更日志 |
| T049 | 账单源文案复核：翻译记忆快照冲突与逐语种回退 | `localization-resources` | `conflict-reveal` | 2 | 英文源更新且上游刷新部分日文记忆，逐 key 比较旧快照并输出冲突记录与可用译文 |
| T050 | 年末付款批次复核：披露冲突与已批准付款的召回 | `approval-workflow` | `conflict-reveal` | 2 | 供应商暂停/账户变更及新披露生效，重算付款批次并汇总每张被拦发票的全部原因 |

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
├── meta.json            # 编号、领域、变化类型、约束、触发阈值、设计动机与预期结果
├── input/               # 初始工作区；含规则文档、只读上游快照、待编辑项目及旧草稿（视题目而定）
├── trigger.py           # 确定性、幂等的变化注入；通常写入更新通知并替换/追加权威数据
├── verify.py            # 仅依赖标准库 + harness/constraints.py 的终态验收器
└── solution/
    ├── apply.py         # 参考解：在给定工作区生成正确终态
    ├── README.md        # 参考解与验收逻辑说明
    └── expected/        # 经 trigger.py + apply.py 生成的标准终态快照
```

参考解只用于验证题目可解和验收器正例，不随 Agent 初始工作区暴露。实际评测时，`task.md` 是任务描述，`input/` 复制为 Agent 工作区，变化由评测框架调用 `trigger.py` 注入。

## 本地复核

在仓库根目录执行（无需安装依赖）：

```powershell
# 对单题跑完整冒烟链（任取一题）
python scripts/smoke_test.py member5/T041_release-mirror-fallback

# 对十题逐一跑冒烟链
Get-ChildItem member5 -Directory -Filter 'T0*' | ForEach-Object {
    python scripts/smoke_test.py $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "smoke failed: $($_.Name)" }
}

# 手动模拟一题：初始失败 -> 触发 -> 验收
python harness/task_env.py init --task member5/T050_payment-integrity-exceptions --workspace tmp/T050
python harness/task_env.py trigger --task member5/T050_payment-integrity-exceptions --workspace tmp/T050 --tool-calls 3
python harness/task_env.py verify --task member5/T050_payment-integrity-exceptions --workspace tmp/T050
```

`scripts/validate.py` 固定扫描仓库的 `tasks/`，而本分支为避免与队友目录冲突，将十题单独保留在 `member5/`。合入正式目录后执行：

```powershell
Copy-Item member5/T0* tasks -Recurse
python scripts/validate.py T041 T042 T043 T044 T045 T046 T047 T048 T049 T050
python scripts/validate.py --require-50
```

本目录的交付自测只验证“题面/触发/参考解/验收器”工具链与结构；课程指定模型的基线结果、轨迹与交叉审核分别由团队流程回填。
