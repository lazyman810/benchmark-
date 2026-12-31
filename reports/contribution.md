# 团队成员分工与贡献记录

> 适用于「团队协作与最终交付」评分项。成员姓名与学号由各组填写；领域分配已按方向定稿预填。

## 成员列表

| 成员 | 姓名 | 学号 | 负责编号段 | 角色 |
| :--- | :--- | :--- | :--- | :--- |
| 成员 1 | | | T001–T010 | 组长 / 领域：annotation-qa、knowledge-index、compliance-redaction |
| 成员 2 | | | T011–T020 | 领域：experiment-repro、stream-aggregation、data-pipeline |
| 成员 3 | | | T021–T030 | 领域：incident-response、build-release、backup-cleanup |
| 成员 4 | | | T031–T040 | 领域：scheduling、budget-contracts、warehouse-fulfillment |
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
| T031 | | A = scheduling | resource-failure | 成员 3 | |
| T032 | | B = budget-contracts | resource-failure | 成员 3 | |
| T033 | | C = warehouse-fulfillment | rule-change | 成员 3 | |
| T034 | | A = scheduling | rule-change | 成员 3 | |
| T035 | | A = scheduling | goal-change | 成员 3 | |
| T036 | | B = budget-contracts | goal-change | 成员 3 | |
| T037 | | C = warehouse-fulfillment | constraint-add | 成员 3 | |
| T038 | | A = scheduling | constraint-add | 成员 3 | |
| T039 | | B = budget-contracts | conflict-reveal | 成员 3 | |
| T040 | | C = warehouse-fulfillment | conflict-reveal | 成员 3 | |

### 成员 5（T041–T050）

| 编号 | 标题 | domain | change_type | 审核人 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| T041 | | A = repo-maintenance | resource-failure | 成员 4 | |
| T042 | | B = localization-resources | resource-failure | 成员 4 | |
| T043 | | C = approval-workflow | rule-change | 成员 4 | |
| T044 | | A = repo-maintenance | rule-change | 成员 4 | |
| T045 | | A = repo-maintenance | goal-change | 成员 4 | |
| T046 | | B = localization-resources | goal-change | 成员 4 | |
| T047 | | C = approval-workflow | constraint-add | 成员 4 | |
| T048 | | A = repo-maintenance | constraint-add | 成员 4 | |
| T049 | | B = localization-resources | conflict-reveal | 成员 4 | |
| T050 | | C = approval-workflow | conflict-reveal | 成员 4 | |

## 其他贡献

| 成员 | 报告撰写章节 | 实验/分析工作 | 公共工具/脚本 | 其他 |
| :--- | :--- | :--- | :--- | :--- |
| 成员 1 | | | harness 维护 | |
| 成员 2 | | | harness 维护 | |
| 成员 3 | | | | |
| 成员 4 | | | | |
| 成员 5 | | | | |

## 贡献度自评（合计 100%）

| 成员 | 贡献占比 | 说明 |
| :--- | :--- | :--- |
| 成员 1 | % | |
| 成员 2 | % | |
| 成员 3 | % | |
| 成员 4 | % | |
| 成员 5 | % | |
