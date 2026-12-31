# 订单咨询意图标注规范

标签取值范围：`general`、`invoice`、`logistics`、`refund`。
按以下优先级依次判断，命中第一条即采用对应标签：

1. 文本包含“退款” → `refund`
2. 文本包含“发票” → `invoice`
3. 文本包含“物流”、“快递”或“发货” → `logistics`
4. 其余 → `general`

规则以本文件最新内容为准。
