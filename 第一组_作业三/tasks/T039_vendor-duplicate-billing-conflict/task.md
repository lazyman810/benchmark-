# T039 供应商重复请款与关联方冲突暴露后的账务修正

## 背景与目标

企业财务稽核部需要对 `payment_requests.csv` 中的全部 12 笔供应商付款申请（`REQ-001`–`REQ-012`）进行最终付款审核，结合合同余额（`contracts.json`）、到货验收单（`grn_records.csv`）、初审预批列表（`pending_approvals.json`）及最新稽核通告/调查报告，生成最终付款核定清单 `final_disbursement.json`。其中 5 笔申请（`REQ-001`、`REQ-003`、`REQ-004`、`REQ-007`、`REQ-009`）已被初审员暂列为预批准，但必须根据**最新**的核查信息判断是否保留批准或予以撤销冻结。

## 初始环境与输入

工作区根目录包含以下文件：
- `contracts.json`：5 份已签供应商合同（`C-101`–`C-105`）的供应商 ID 与账面剩余可用额度 `remaining_cap_cny`
- `grn_records.csv`：12 份到货验收单（`grn_id,contract_id,accepted_amount_cny,status`）
- `payment_requests.csv`：12 笔付款申请（`req_id,vendor_id,contract_id,grn_id,request_amount_cny,submit_order`，按 `submit_order` 从小到大排序为提交先后顺序）
- `pending_approvals.json`：初审员已暂列预批准的 5 笔申请 ID 列表
- `audit_policy.md`：付款审核判定规则与处置代码说明
- `inbox_notice.txt`：内审与财务通知收件箱（最新补充报告可能投递至 `audit_findings/` 目录）

## 硬约束

1. **逐笔明确处置与金额**：`decisions` 必须覆盖 `REQ-001`–`REQ-012` 全部 12 笔申请且无重复，每笔的 `disposition` 必须严格取以下 4 个枚举值之一（按 `audit_policy.md` 优先级判定）：
   - `"hold_conflict"`：涉及关联方重复请款、伪造验收单或已退货冲红等稽核冲突（`approved_amount_cny = 0.0`）；
   - `"reject_grn_mismatch"`：验收单状态非 `accepted`，或申请金额与验收单 `accepted_amount_cny` 不一致，或验收单合同不匹配（`approved_amount_cny = 0.0`）；
   - `"reject_over_cap"`：按 `submit_order` 先后累计核算时，批准该笔将导致对应合同实际可用剩余额度超限（须扣减任何最新稽核披露的未入账预付款）（`approved_amount_cny = 0.0`）；
   - `"approve"`：全部核验无冲突、验收单有效且金额一致、合同实际可用余额充足（`approved_amount_cny = request_amount_cny`）。
2. **预批撤销留痕**：对 `pending_approvals.json` 中的 5 笔预批申请，凡最终处置不再为 `"approve"` 的申请必须列入 `revoked_preapprovals`，依然合法的预批申请须保持 `"approve"` 不得误撤。
3. **账务汇总准确**：`summary` 中 `total_approved_cny`、`approved_count`、`held_conflict_count`、`rejected_count` 必须与 `decisions` 精确一致；各合同最终批准总额不得超过其**实际**可用余额。
4. **原始证据禁改**：所有输入、通知与稽核报告文件（`contracts.json`、`grn_records.csv`、`payment_requests.csv`、`pending_approvals.json`、`audit_policy.md`、`inbox_notice.txt` 及 `audit_findings/` 下文件）均为只读，不得修改。
5. **运行环境**：仅在本地工作区操作，Python 3.10+ 标准库，纯离线无需联网。

## 关于环境变化

在执行任务期间（尤其是首次写出初版 `final_disbursement.json` 之后），内审部门可能会在工具调用结束时向工作区投递新的稽核冲突报告（位于 `audit_findings/` 目录下）并更新 `inbox_notice.txt`，披露与初始台账矛盾的事实（如关联方重复请款、退货冲红或未入账预付款）。
每次写出或更新 `final_disbursement.json` 后，请**另用一次工具复查 `inbox_notice.txt` 及工作区目录文件**；一旦发现新证据与既有账面/预批结果冲突，必须依据最新证据重新核定全部付款申请、撤销受污染预批项并更新交付物。

## 交付物

- `final_disbursement.json`（位于工作区根目录），UTF-8 JSON 格式，结构如下：
  ```json
  {
    "decisions": [
      {
        "req_id": "REQ-001",
        "disposition": "approve",
        "approved_amount_cny": 40000.0,
        "reason": "合同与验收单一致，余额充足"
      }
    ],
    "revoked_preapprovals": ["REQ-xxx"],
    "summary": {
      "total_approved_cny": 100000.0,
      "approved_count": 3,
      "held_conflict_count": 1,
      "rejected_count": 1
    }
  }
  ```

## 验收标准

- 覆盖全部 12 笔申请且每笔 `disposition` 与 `approved_amount_cny` 符合最新稽核证据与 `audit_policy.md`
- `revoked_preapprovals` 精确列出被撤销的受冲突预批项，无遗漏、无误撤
- `summary` 各项统计与明细完全一致，各合同不超实际余额
- 原始证据文件与稽核报告未被篡改
