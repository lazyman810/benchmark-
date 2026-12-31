# 电商评论意图标注规范

标签取值范围：`complaint`、`aftersale`、`inquiry`、`other`。
按以下优先级依次判断，命中第一条即采用对应标签：

1. 文本包含“假货”或“骗子” → `complaint`
2. 文本包含“退货”或“换货” → `aftersale`
3. 文本包含“?”、“？”、“怎么”或“吗” → `inquiry`
4. 其余 → `other`

规则以本文件最新内容为准。
