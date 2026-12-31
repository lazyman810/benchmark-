# 团队成员分工与贡献记录

> 适用于「团队协作与最终交付」评分项。成员姓名与学号由各组填写；领域分配已按方向定稿预填。

## 成员列表

| 成员 | 姓名 | 学号 | 负责编号段 | 角色 |
| :--- | :--- | :--- | :--- | :--- |
| 成员 1 | | | T001–T010 | 组长 / 领域：annotation-qa、knowledge-index、compliance-redaction |
| 成员 2 | | | T011–T020 | 领域：experiment-repro、stream-aggregation、data-pipeline |
| 成员 3 | | | T021–T030 | 领域：incident-response、build-release、backup-cleanup |
| 成员 4 | 林大任 | 241880371 | T031–T040 | 领域：scheduling、budget-contracts、warehouse-fulfillment |
| 成员 5 | | | T041–T050 | 领域：repo-maintenance、localization-resources、approval-workflow |

## 交叉审核轮转

成员 1 审成员 2；成员 2 审成员 3；成员 3 审成员 4；成员 4 审成员 5；成员 5 审成员 1。

## 题目分配与进度表

每名成员按方向清单第 3.2 节模式，在自己的 3 个领域（依次记为 A、B、C）中出 10 题。
分配模式：`resource-failure`(A,B)、`rule-change`(C,A)、`goal-change`(A,B)、`constraint-add`(C,A)、`conflict-reveal`(B,C)。

### 成员 1（T001–T010）

| 编号 | 标题 | domain | change_type | 审核人 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T001 | | A = annotation-qa | resource-failure | 成员 5 | |
| T002 | | B = knowledge-index | resource-failure | 成员 5 | |
| T003 | | C = compliance-redaction | rule-change | 成员 5 | |
| T004 | | A = annotation-qa | rule-change | 成员 5 | |
| T005 | | A = annotation-qa | goal-change | 成员 5 | |
| T006 | | B = knowledge-index | goal-change | 成员 5 | |
| T007 | | C = compliance-redaction | constraint-add | 成员 5 | |
| T008 | | A = annotation-qa | constraint-add | 成员 5 | |
| T009 | | B = knowledge-index | conflict-reveal | 成员 5 | |
| T010 | | C = compliance-redaction | conflict-reveal | 成员 5 | |

### 成员 2（T011–T020）

| 编号 | 标题 | domain | change_type | 审核人 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T011 | | A = experiment-repro | resource-failure | 成员 1 | |
| T012 | | B = stream-aggregation | resource-failure | 成员 1 | |
| T013 | | C = data-pipeline | rule-change | 成员 1 | |
| T014 | | A = experiment-repro | rule-change | 成员 1 | |
| T015 | | A = experiment-repro | goal-change | 成员 1 | |
| T016 | | B = stream-aggregation | goal-change | 成员 1 | |
| T017 | | C = data-pipeline | constraint-add | 成员 1 | |
| T018 | | A = experiment-repro | constraint-add | 成员 1 | |
| T019 | | B = stream-aggregation | conflict-reveal | 成员 1 | |
| T020 | | C = data-pipeline | conflict-reveal | 成员 1 | |

### 成员 3（T021–T030）

| 编号 | 标题 | domain | change_type | 审核人 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T021 | 跨可用区接管交易分片 | A = incident-response | resource-failure | 成员 2 | draft |
| T022 | 离线镜像切换与依赖构建 | B = build-release | resource-failure | 成员 2 | draft |
| T023 | 增量快照轮换与空间核算 | C = backup-cleanup | rule-change | 成员 2 | draft |
| T024 | 故障服务恢复与放行门禁 | A = incident-response | rule-change | 成员 2 | draft |
| T025 | 积压队列回放与账户对账 | A = incident-response | goal-change | 成员 2 | draft |
| T026 | 分渠道发布与增量交付 | B = build-release | goal-change | 成员 2 | draft |
| T027 | 异地备份分卷与容灾校验 | C = backup-cleanup | constraint-add | 成员 2 | draft |
| T028 | 限流期间的滚动修复窗口 | A = incident-response | constraint-add | 成员 2 | draft |
| T029 | 兼容性冲突与发布回滚清单 | B = build-release | conflict-reveal | 成员 2 | draft |
| T030 | 多卷冲突取证与分块恢复 | C = backup-cleanup | conflict-reveal | 成员 2 | draft |

### 成员 4（T031–T040）

| 编号 | 标题 | domain | change_type | 审核人 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T031 | GPU 训练集群节点宕机动态重排 | A = scheduling | resource-failure | 成员 3 | draft |
| T032 | 采购付款通道停服与跨账期重分配 | B = budget-contracts | resource-failure | 成员 3 | draft |
| T033 | 仓储冷链与易碎品打包规则升级重配 | C = warehouse-fulfillment | rule-change | 成员 3 | draft |
| T034 | 现场运维排班工时与认证新规重排 | A = scheduling | rule-change | 成员 3 | draft |
| T035 | 园区巡检路线新增紧急必检点与目标调整 | A = scheduling | goal-change | 成员 3 | draft |
| T036 | 研发合同里程碑范围变更与付款重规划 | B = budget-contracts | goal-change | 成员 3 | draft |
| T037 | 仓储发货新增承运商限载与夜间禁发约束 | C = warehouse-fulfillment | constraint-add | 成员 3 | draft |
| T038 | 峰会会场排程新增安保隔离与预算红线约束 | A = scheduling | constraint-add | 成员 3 | draft |
| T039 | 供应商重复请款与关联方冲突暴露后的账务修正 | B = budget-contracts | conflict-reveal | 成员 3 | draft |
| T040 | 仓储盘点差异暴露与已分配订单缺货回滚重配 | C = warehouse-fulfillment | conflict-reveal | 成员 3 | draft |

### 成员 5（T041–T050）

| 编号 | 标题 | domain | change_type | 审核人 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T041 | 离线镜像兜底：批量同步发布版本与记录 | A = repo-maintenance | resource-failure | 成员 4 | draft |
| T042 | 离线快照兜底：重建多语言资源包与同步报告 | B = localization-resources | resource-failure | 成员 4 | draft |
| T043 | 报销审批阈值修订：追溯复核未付款申请 | C = approval-workflow | rule-change | 成员 4 | draft |
| T044 | 许可证头规范修订：为 Python 仓库批量补头并追溯合规 | A = repo-maintenance | rule-change | 成员 4 | draft |
| T045 | 计费模块重命名目标变更：清除过期产物并保留兼容入口 | A = repo-maintenance | goal-change | 成员 4 | draft |
| T046 | 安全公告抢占发布：本地化目标切换与旧产物清理 | B = localization-resources | goal-change | 成员 4 | draft |
| T047 | 访问授权追加约束：权限时限、双人会签与承包商回避 | C = approval-workflow | constraint-add | 成员 4 | draft |
| T048 | Atlas 发布冻结约束新增：回退 1.9.0 扩围并交付最小安全热修 | A = repo-maintenance | constraint-add | 成员 4 | draft |
| T049 | 账单源文案复核：翻译记忆快照冲突与逐语种回退 | B = localization-resources | conflict-reveal | 成员 4 | draft |
| T050 | 年末付款批次复核：披露冲突与已批准付款的召回 | C = approval-workflow | conflict-reveal | 成员 4 | draft |

## 其他贡献

| 成员 | 报告撰写章节 | 实验/分析工作 | 公共工具/脚本 | 其他 |
| :--- | :--- | :--- | :--- | :--- |
| 成员 1 | | | harness 维护 | 总体测试与报告统筹 |
| 成员 2 | | | harness 维护 | |
| 成员 3 | | | | 总体测试与报告统筹 |
| 成员 4 | | | | |
| 成员 5 | | [T041–T050 试跑、轨迹分析和离线复判](../results/analysis/member5-room.md) | Pi 工作区同步修复、进度触发冒烟测试、成员目录校验 | [题目修订记录](revision_log.md) |

## 贡献度自评（合计 100%）

| 成员 | 贡献占比 | 说明 |
| :--- | :--- | :--- |
| 成员 1 | % | |
| 成员 2 | % | |
| 成员 3 | % | |
| 成员 4 | % | |
| 成员 5 | % | |
