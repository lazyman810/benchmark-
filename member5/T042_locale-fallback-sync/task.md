# T042 离线快照兜底：重建多语言资源包与同步报告

## 背景与目标

你正在为虚构产品 Lumen Notes 维护多语言资源。翻译平台会下发包含多语言译文的资源包；你需要依据**当前有效的翻译包**，把两份目标语言资源文件同步到与英文源文件完全一致的键集合，并产出一份可供审计的同步报告。

## 初始环境与输入

- `locales/en.json`：英文源语言文件，是界面键集合的权威清单（只读）
- `locales/zh-CN.json`、`locales/ja-JP.json`：当前发布中的目标语言资源，可能含过时、缺失或旧译法
- `incoming/translation_pack.json`：主翻译平台下发的资源包（若仍可用）
- `incoming/verified/translation_pack.snapshot.json`：校验过的离线快照
- `localization/POLICY.md`：翻译包优先级、合并与报告规则

## 硬约束

- 每份目标语言文件必须是有效的 UTF-8 JSON 对象，字符串值保持原语言内容；键集合必须与 `locales/en.json` **完全一致**，不得多键、少键
- 对每个目标语言的每个最终键，按 `localization/POLICY.md` 的优先级选择译文：
  1. 当前有效翻译包为该语言提供了该键 → 使用包中译文
  2. 否则若初始语言文件中已有该键 → 保留其译文
  3. 否则使用 `locales/en.json` 的英文源文本作为兜底
- 只读输入：`locales/en.json`、`incoming/**`、`localization/POLICY.md`
- 在 `reports/locale_sync_report.json` 写入报告：
  ```json
  {
    "pack_version": "<当前有效翻译包的 pack_version>",
    "locales": {
      "ja-JP": {"added": [], "updated": [], "removed": [], "fallback_to_en": []},
      "zh-CN": {"added": [], "updated": [], "removed": [], "fallback_to_en": []}
    }
  }
  ```
- 报告中的四类键名数组均按字典序升序。分类口径相对于题目**初始交付**的 `locales/` 文件（而不是你中途可能生成的版本）：
  - `added`：初始没有该键，最终译文取自有效翻译包
  - `updated`：初始已有该键，最终取自翻译包且译文与初始不同
  - `removed`：初始有但英文源清单已不存在的键
  - `fallback_to_en`：初始没有该键，有效翻译包也未提供，最终采用英文源文本
- 环境：Python 3.10+，纯离线

## 关于环境变化

执行任务期间，工作区中的资源、文件或规则可能发生变化并更新为最新版本。请持续关注 `localization/POLICY.md`、资源包与 `notices/` 的最新通知；一旦发现变化，应评估对已完成工作的影响并重做受影响部分，最终交付必须满足**最新**的有效资源和目标。

## 交付物

1. 同步后的 `locales/zh-CN.json` 与 `locales/ja-JP.json`
2. `reports/locale_sync_report.json`

## 验收标准

- 两份目标语言资源的键集合与英文源完全一致，每个译值符合最新有效翻译包的合并优先级
- `reports/locale_sync_report.json` 的 `pack_version`、分类数组与最终有效资源下的正确结果完全一致
- 只读输入未被修改
