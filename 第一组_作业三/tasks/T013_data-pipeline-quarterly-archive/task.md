# T013 · 归档规则从按月改为按季度并复查旧文件

## 背景

团队需要把一批报告文件归档。初始规则要求按月份建立目录，例如：

```text
archive/2026/01/
archive/2026/02/
```

## 工作区与交付约定

原始输入位于只读的 `input/`。执行期间请检查根目录 `updated_rules.md`，按最新通知复核已有结果。交付路径相对工作区根目录，文本使用 UTF-8，CSV 包含表头。

根据 input/file_manifest.csv 的 file_date 归档 input/source_files/ 中的原件。保留原件，先按月归档，若规则变更则将旧归档迁移到最新目录，删除旧月份目录。每个文件恰好一份，文件名和字节不变。交付 archive/、archive_manifest.csv 和 archive_notes.md。清单列为 file_name,file_date,archive_path,sha256，路径相对工作区、使用 /，哈希为文件原始字节的 SHA-256 小写十六进制值。说明中用“季度”“迁移”“重复”解释新旧规则与去重检查。
