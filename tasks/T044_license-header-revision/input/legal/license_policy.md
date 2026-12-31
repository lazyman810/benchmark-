# Python 许可证头规范（v1）

- 版本：1
- 生效：2026-12-20

## 适用范围

第一方 Python 源文件：`services/**`、`scripts/**`、`tools/**`、`tests/**`、`generated/**` 下全部 `.py` 文件。
`vendor/**` 为第三方 vendored 代码，不适用本规范，不得改动。

## 必需头部

每个第一方 `.py` 文件开头必须恰有如下两行：

```python
# Copyright (c) 2026 Acme Labs
# SPDX-License-Identifier: MIT
```

放置规则：若首行是 `#!` shebang，shebang 保持第一行，头紧随其后；否则头从文件第一行开始。如有 Python 编码声明，保持其原位置，管理头放在编码声明之后。只替换 Acme 的两行管理头，保留其他权利人行和字符串常量。已有旧头就替换，不重复添加；除许可证头以外不得改动任何内容，也不要额外添加空行。
