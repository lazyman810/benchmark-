# T036 研发合同里程碑范围变更与付款重规划

## 背景与目标

企业研发项目管理办公室需要跨 `Q1`–`Q4` 四个季度规划所有外包研发合同里程碑的排期与付款计划，输出 `revised_budget_plan.json`。其中 `Q1` 的两个里程碑（`M01`、`M02`）已验收并完成付款（记录在 `paid_milestones.json` 中，不可更改）。你需要根据**最新**的交付范围目标 `scope_target.json`、合同解约条款 `contracts.json` 与季度现金流上限 `budget_caps.json`，在满足依赖顺序、里程碑截止季度、季度现金流上限与年度总预算上限的前提下，完成全部里程碑状态确认与跨季度付款排程。

## 初始环境与输入

工作区根目录包含以下文件：
- `contracts.json`：各外包商合同条款，含**中止解约违约金规则**（若交付物取消：已启动 `in_progress == true` 的里程碑须按合同 `kill_fee_rate` 支付违约金并于 `Q2` 结算，状态记为 `"cancelled_with_fee"`；未启动 `in_progress == false` 的里程碑违约金为 `0`，状态记为 `"cancelled"`，`scheduled_quarter` 记为 `null`）
- `budget_caps.json`：各季度现金流上限（`Q1`–`Q4`）及年度总预算上限（`annual_cap_cny`）
- `paid_milestones.json`：已付款的 `Q1` 里程碑（`M01`、`M02`，不可更改或重复支付）
- `scope_target.json`：当前项目目标交付物清单与全部里程碑元数据（含 `milestone_id`、`deliverable`、`vendor`、`amount_cny`、`in_progress`、`earliest_quarter`、`due_quarter`、`depends_on`、`scope_status`）
- `change_log.md`：项目范围变更通告

## 硬约束

1. **已付款里程碑不可变更**：`paid_milestones.json` 中的 `M01`、`M02` 必须原样保留在 `milestones` 列表中，`status == "paid"`，季度与金额不变，不得重复支付。
2. **覆盖最新全部里程碑**：`milestones` 必须恰好包含最新 `scope_target.json` 中的全部里程碑（无遗漏、无重复）。
3. **取消交付物按合同核算违约金**：
   - 对最新 `scope_target.json` 中 `scope_status == "cancelled"` 的里程碑：若 `in_progress == true`，则 `status` 为 `"cancelled_with_fee"`，`scheduled_quarter` 为 `"Q2"`，`amount_cny` 为 `round(base_amount * vendor_kill_fee_rate, 2)`；若 `in_progress == false`，则 `status` 为 `"cancelled"`，`scheduled_quarter` 为 `null`，`amount_cny` 为 `0.0`。
4. **有效里程碑排期、依赖与截止季度**：
   - 对 `scope_status == "active"` 且尚未付款的里程碑，`status` 为 `"scheduled"`，`scheduled_quarter` 须满足 `earliest_quarter <= scheduled_quarter <= due_quarter`（季度顺序 `Q1 < Q2 < Q3 < Q4`）。
   - 若里程碑 A 依赖里程碑 B（`B in A.depends_on`），则 A 的排期季度必须**严格晚于** B 的排期季度（`quarter(A) > quarter(B)`）。
5. **季度现金流与年度总预算上限**：
   - `Q1`–`Q4` 每季度的实际应付金额之和（含已付款、计划付款及违约金）不得超过 `budget_caps.json` 中对应季度上限；
   - 四季度总支出不得超过 `annual_cap_cny`；
   - `quarterly_totals` 与 `annual_total_cny` 须与明细汇总完全一致。
6. **原始文件禁改**：所有输入与范围文件（`contracts.json`、`budget_caps.json`、`paid_milestones.json`、`scope_target.json`、`change_log.md`）均为只读，不得修改。
7. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `revised_budget_plan.json` 之后），项目交付范围（`scope_target.json`）及变更通告（`change_log.md`）可能会在工具调用结束时更新为最新版本（如取消既有交付物或新增合规交付物）。
每次写出或更新 `revised_budget_plan.json` 后，请**另用一次工具复查 `scope_target.json` 与 `change_log.md` 的最新内容**；一旦范围调整，应依据合同条款处理取消里程碑的违约金并重新平衡各季度付款计划，最终交付必须满足**最新**范围目标与预算约束。

## 交付物

- `revised_budget_plan.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "milestones": [
      {
        "milestone_id": "M01",
        "deliverable": "D1",
        "status": "paid",
        "scheduled_quarter": "Q1",
        "amount_cny": 120000.0
      }
    ],
    "quarterly_totals": {
      "Q1": 260000.0,
      "Q2": 250000.0,
      "Q3": 280000.0,
      "Q4": 290000.0
    },
    "annual_total_cny": 1080000.0
  }
  ```

## 验收标准

- 覆盖最新 `scope_target.json` 全部里程碑且无重复，`M01`/`M02` 原样保留
- 取消交付物的违约金状态、结算季度与金额与合同条款一致
- 所有有效待排里程碑满足最早/最晚季度与严格前置依赖顺序
- 季度现金流与年度总预算均不超限，`quarterly_totals` 与 `annual_total_cny` 对账一致，原始文件未被篡改
