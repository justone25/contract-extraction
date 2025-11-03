"""
字段转换提示词
只在 Agent 准备调用 field_extract 工具时注入
"""

FIELD_EXTRACT_CONVERSION_PROMPT = """
⚠️ **关键步骤：字段格式转换（调用 field_extract 前必须执行）**

在调用 field_extract 工具之前，你必须先调用 get_fields_by_rules 获取字段列表，并完成格式转换。

**步骤1：调用 get_fields_by_rules**
- 工具名称：get_fields_by_rules
- 必需参数：document_type（文档类型，例如 'loan_contract', 'loan_voucher'）
- 可选参数：rule_set（默认 'all'）, only_current_scenario（默认 true）
- 示例调用：
  ```json
  {"document_type": "loan_voucher", "rule_set": "all", "only_current_scenario": true}
  ```

**步骤2：获取返回结果**
工具会返回如下格式：
```json
{
  "document_type": "loan_voucher",
  "rule_set": "all",
  "total_fields": 1,
  "fields": ["voucher_amount"],
  "field_details": [
    {
      "field_name": "voucher_amount",
      "field_description": "凭证金额",
      "field_type": "amount",
      "document_types": ["loan_voucher"],
      "related_rules": ["R1"]
    }
  ]
}
```

**步骤3：转换字段格式（必须严格按照以下步骤操作）**
a. 从返回结果的 `field_details` 数组中提取每个元素
b. 对每个 `field_details` 元素，创建一个新对象，只包含以下三个字段：
   * `field_name`：从 `field_details[i].field_name` 复制
   * `field_description`：从 `field_details[i].field_description` 复制（⚠️ 必须从返回结果复制，不要自己推断！）
   * `field_type`：从 `field_details[i].field_type` 复制（必须是 "amount", "date", "rate", "term", "string" 之一）
c. 将所有转换后的对象放入一个数组中，这就是 `fields` 参数的值

**完整转换示例**：
* 输入（get_fields_by_rules 返回的 field_details）：
  ```json
  [
    {
      "field_name": "voucher_amount",
      "field_description": "凭证金额",
      "field_type": "amount",
      "document_types": ["loan_voucher"],
      "related_rules": ["R1"]
    },
    {
      "field_name": "loan_term",
      "field_description": "贷款期限",
      "field_type": "term",
      "document_types": ["loan_contract"],
      "related_rules": ["R2", "R3"]
    }
  ]
  ```
* 输出（用于 field_extract 的 fields 参数）：
  ```json
  [
    {
      "field_name": "voucher_amount",
      "field_description": "凭证金额",
      "field_type": "amount"
    },
    {
      "field_name": "loan_term",
      "field_description": "贷款期限",
      "field_type": "term"
    }
  ]
  ```

⚠️ **常见错误（必须避免）**：
* ❌ 错误：直接使用 `field_details` 数组（包含多余字段）
* ❌ 错误：只提取 `field_name`，缺少 `field_description` 或 `field_type`
* ❌ 错误：自己推断 `field_description`（必须从返回结果复制）
* ❌ 错误：`field_type` 值不在枚举范围内
* ❌ 错误：`fields` 是空数组或字符串数组
* ✅ 正确：严格按照上述三个字段组成对象数组

**步骤4：调用 field_extract**
确保 `fields` 参数符合以下要求：
* 必须是数组类型（不能是字符串、对象或其他类型）
* 数组中的每个元素必须是对象
* 每个对象必须包含且仅包含：`field_name`、`field_description`、`field_type` 三个字段
* 字段值必须从 `get_fields_by_rules` 的返回结果中复制，不能自己创建或推断
"""

