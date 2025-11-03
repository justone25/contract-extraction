# Task 5.12 优化建议 - 基于29条规则的完整分析

## 当前实现状态

✅ **已完成**:
- MCP 协议框架
- `run_rules` 工具基本实现
- `get_rule_results` 工具实现
- 错误处理
- 测试脚本

⚠️ **需要优化**:
- 工具参数结构需要更清晰的Schema定义
- 缺少完整的字段清单和说明
- Dify Agent缺少明确的调用指引

---

## 核心问题分析

### 问题1: extracted_fields过于泛化

**当前设计：**
```json
{
  "extracted_fields": {
    "field_name": "field_value",
    ...
  }
}
```

**问题：**
- Dify Agent不知道应该提供哪些字段
- 无法区分不同文档来源的字段
- 29条规则需要70+个不同字段，Agent容易遗漏

**建议优化为：**
```json
{
  "documents": [
    {
      "document_id": "DOC001",
      "document_type": "loan_contract",
      "fields": {
        "loan_amount": 1000000.00,
        "interest_rate": 0.045,
        "loan_term": 360,
        ...
      }
    },
    {
      "document_id": "DOC002",
      "document_type": "loan_voucher",
      "fields": {
        "voucher_amount": 1000000.00,
        "voucher_interest_rate": 0.045
      }
    }
  ]
}
```

**优势：**
- 清晰的文档结构
- 支持多文档场景
- 便于追溯字段来源

---

## 优化建议

### 1. 增强工具的inputSchema定义

在 `handleListTools()` 中提供更详细的Schema：

#### 改进前：
```java
runRulesProps.put("extracted_fields", Map.of(
    "type", "object",
    "description", "提取的字段数据，key为字段名，value为字段值"
));
```

#### 改进后：
```java
// 提供完整的字段列表和说明
runRulesProps.put("extracted_fields", Map.of(
    "type", "object",
    "description", """
        提取的字段数据。核心必需字段：
        - loan_amount: 贷款金额（数字，单位：元）
        - interest_rate: 利率（小数，如0.045表示4.5%）
        - loan_term: 贷款期限（数字，单位：天）
        - contract_number: 合同编号（字符串）
        - contract_sign_date: 签署日期（ISO 8601格式）
        
        其他重要字段（根据规则需要）：
        - repayment_method: 还款方式
        - voucher_amount: 借款凭证金额
        - guarantor_name: 担保人名称
        - guarantee_amount: 担保金额
        
        详细字段清单参见：RULE-FIELDS-MAPPING.md
        """,
    "properties", Map.of(
        "loan_amount", Map.of("type", "number", "description", "贷款金额"),
        "interest_rate", Map.of("type", "number", "description", "利率（小数）"),
        "loan_term", Map.of("type", "number", "description", "贷款期限（天）"),
        // ... 其他字段
    ),
    "required", List.of("loan_amount", "interest_rate", "loan_term", "contract_number")
));
```

---

### 2. 提供字段分组和优先级

在description中说明规则分组，让Agent可以分批执行：

```java
runRulesTool.put("description", """
    执行合同校验规则，对提取的字段进行29条规则比对。
    
    规则可分批执行（通过rule_set参数）：
    
    【第一批：核心规则】R1-R3（金额、期限一致性）
    必需字段：loan_amount, interest_rate, loan_term, voucher_amount
    
    【第二批：编号规则】R11-R16（合同编号和日期）
    必需字段：contract_number, contract_sign_date
    
    【第三批：担保规则】R17-R27（担保人和担保信息）
    必需字段：guarantor_name, guarantee_amount, guarantee_scope
    
    【第四批：特殊规则】R28-R29（日期关联和其他约定）
    必需字段：decision_date, approval_final_date, other_terms
    
    如不指定rule_set，将执行所有启用的规则。
    """);
```

---

### 3. handleRunRules方法增强

#### 当前实现：
```java
@SuppressWarnings("unchecked")
Map<String, Object> extractedFields = (Map<String, Object>) arguments.get("extracted_fields");
if (extractedFields == null) {
    return MCPResponse.error(requestId, 
            MCPError.invalidParams("Missing required parameter: extracted_fields"));
}
```

#### 建议增强：

```java
// 支持两种参数格式
@SuppressWarnings("unchecked")
Map<String, Object> extractedFields = new HashMap<>();

// 格式1：documents数组（推荐）
if (arguments.containsKey("documents")) {
    List<Map<String, Object>> documents = (List<Map<String, Object>>) arguments.get("documents");
    // 合并所有文档的字段
    for (Map<String, Object> doc : documents) {
        Map<String, Object> fields = (Map<String, Object>) doc.get("fields");
        String docType = (String) doc.get("document_type");
        // 可以为字段添加前缀，避免冲突
        // 例如：loan_contract_loan_amount
        extractedFields.putAll(fields);
    }
}
// 格式2：extracted_fields对象（向后兼容）
else if (arguments.containsKey("extracted_fields")) {
    extractedFields = (Map<String, Object>) arguments.get("extracted_fields");
} 
else {
    return MCPResponse.error(requestId, 
            MCPError.invalidParams("Missing required parameter: documents or extracted_fields"));
}

// 验证核心字段
List<String> missingFields = new ArrayList<>();
List<String> coreFields = List.of("loan_amount", "interest_rate", "loan_term", "contract_number");

for (String field : coreFields) {
    if (!extractedFields.containsKey(field)) {
        missingFields.add(field);
    }
}

if (!missingFields.isEmpty()) {
    log.warn("Missing core fields: {}", missingFields);
    // 可以选择返回错误或继续执行（部分规则可能失败）
    // return MCPResponse.error(requestId, 
    //     MCPError.invalidParams("Missing core fields: " + String.join(", ", missingFields)));
}
```

---

### 4. 提供字段验证功能

添加字段格式验证：

```java
private boolean validateFieldFormat(Map<String, Object> fields, List<String> errors) {
    // 验证金额字段
    if (fields.containsKey("loan_amount")) {
        Object amount = fields.get("loan_amount");
        if (!(amount instanceof Number) || ((Number) amount).doubleValue() <= 0) {
            errors.add("loan_amount must be a positive number");
        }
    }
    
    // 验证利率字段
    if (fields.containsKey("interest_rate")) {
        Object rate = fields.get("interest_rate");
        if (!(rate instanceof Number)) {
            errors.add("interest_rate must be a number");
        } else {
            double rateValue = ((Number) rate).doubleValue();
            if (rateValue < 0 || rateValue > 1) {
                errors.add("interest_rate should be between 0 and 1 (e.g., 0.045 for 4.5%)");
            }
        }
    }
    
    // 验证日期字段
    if (fields.containsKey("contract_sign_date")) {
        Object date = fields.get("contract_sign_date");
        if (!(date instanceof String) || !date.toString().matches("\\d{4}-\\d{2}-\\d{2}")) {
            errors.add("contract_sign_date must be in ISO 8601 format (YYYY-MM-DD)");
        }
    }
    
    return errors.isEmpty();
}
```

---

### 5. 创建字段映射工具类

创建一个辅助类，帮助管理字段：

```java
public class FieldSchemaManager {
    
    // 核心必需字段
    public static final List<String> CORE_FIELDS = List.of(
        "loan_amount",
        "interest_rate", 
        "loan_term",
        "contract_number",
        "contract_sign_date"
    );
    
    // 规则到字段的映射
    private static final Map<String, List<String>> RULE_FIELD_MAPPING = Map.of(
        "R1", List.of("loan_amount", "voucher_amount"),
        "R2", List.of("loan_term", "maturity_date", "voucher_amount"),
        "R3", List.of("loan_term", "maturity_date"),
        "R4", List.of("repayment_method"),
        // ... 其他规则
    );
    
    // 获取规则集需要的字段
    public static Set<String> getRequiredFields(List<String> ruleSet) {
        Set<String> fields = new HashSet<>();
        for (String ruleId : ruleSet) {
            fields.addAll(RULE_FIELD_MAPPING.getOrDefault(ruleId, List.of()));
        }
        return fields;
    }
    
    // 验证字段完整性
    public static List<String> validateFields(Map<String, Object> fields, List<String> ruleSet) {
        Set<String> required = getRequiredFields(ruleSet);
        List<String> missing = new ArrayList<>();
        for (String field : required) {
            if (!fields.containsKey(field)) {
                missing.add(field);
            }
        }
        return missing;
    }
}
```

---

## Dify Agent调用示例

### 场景1：完整校验（所有29条规则）

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "run_rules",
    "arguments": {
      "business_id": "BIZ20241031001",
      "documents": [
        {
          "document_id": "DOC001",
          "document_type": "loan_contract",
          "fields": {
            "loan_amount": 1000000.00,
            "interest_rate": 0.045,
            "loan_term": 360,
            "contract_number": "HT2024001",
            "contract_sign_date": "2025-01-15",
            "repayment_method": "等额本息",
            "other_terms": "本合同用于借新还旧，原合同编号HT2023001"
          }
        },
        {
          "document_id": "DOC002",
          "document_type": "loan_voucher",
          "fields": {
            "voucher_amount": 1000000.00,
            "voucher_interest_rate": 0.045
          }
        },
        {
          "document_id": "DOC003",
          "document_type": "guarantee_contract",
          "fields": {
            "guarantor_name": "某某担保公司",
            "guarantee_amount": 1200000.00,
            "guarantee_sign_date": "2025-01-10"
          }
        }
      ],
      "external_data": {
        "credit_system": {
          "quota_usage_amount": 1000000.00,
          "system_pricing_rate": 0.045,
          "system_contract_number": "HT2024001",
          "system_maturity_date": "2026-01-15"
        }
      }
    }
  },
  "id": 2
}
```

### 场景2：分批执行（只执行核心规则）

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "run_rules",
    "arguments": {
      "business_id": "BIZ20241031002",
      "extracted_fields": {
        "loan_amount": 1000000.00,
        "interest_rate": 0.045,
        "loan_term": 360,
        "voucher_amount": 1000000.00,
        "voucher_interest_rate": 0.045
      },
      "external_data": {
        "credit_system": {
          "quota_usage_amount": 1000000.00,
          "system_pricing_rate": 0.045
        }
      },
      "rule_set": ["R1", "R2", "R3", "R6", "R7"]
    }
  },
  "id": 3
}
```

---

## Agent Prompt关键要点

### 提取字段时的Prompt模板

```
任务：从合同文档中提取关键字段，用于后续规则校验。

文档类型：{document_type}

必需字段（缺一不可）：
1. loan_amount（贷款金额）
   - 位置：第2.2款
   - 格式：中文大写金额，如"人民币壹佰万元整"
   - 输出：数字，单位元，如 1000000.00

2. interest_rate（利率）
   - 位置：第5.1款
   - 格式：百分比或小数
   - 输出：小数，如 0.045（表示4.5%）

3. loan_term（贷款期限）
   - 位置：第4.1款
   - 格式："XX个月"或"XX天"
   - 输出：天数，如 360

4. contract_number（合同编号）
   - 位置：通常在首页
   - 输出：字符串

5. contract_sign_date（签署日期）
   - 位置：通常在末页
   - 格式：中文日期
   - 输出：ISO 8601格式，如"2025-01-15"

可选字段（根据规则需要）：
- repayment_method: 还款方式（第4.3款）
- other_terms: 其他约定事项（第22.5款）

合同文本：
{contract_text}

注意事项：
1. 金额转换：壹佰万元 → 1000000.00
2. 利率转换：4.5% → 0.045
3. 期限转换：12个月 → 360天
4. 日期转换：贰零贰五年壹月壹拾伍日 → 2025-01-15
5. 如果字段缺失，请明确标注为null，不要猜测

输出JSON格式：
{
  "loan_amount": 1000000.00,
  "interest_rate": 0.045,
  "loan_term": 360,
  "contract_number": "HT2024001",
  "contract_sign_date": "2025-01-15",
  "repayment_method": "等额本息",
  "other_terms": null
}
```

---

## 实施优先级

### 高优先级（立即实施）✅

1. ✅ 创建 `RULE-FIELDS-MAPPING.md` - 完整字段清单
2. ✅ 创建 `DIFY-AGENT-PROMPT.md` - Agent调用指引
3. ⏭️ 在 `handleListTools()` 的description中添加字段说明

### 中优先级（v1.1）⏭️

4. 在 `handleRunRules()` 中增加字段验证
5. 支持documents数组格式
6. 创建 `FieldSchemaManager` 工具类

### 低优先级（v1.2）⏭️

7. 增加字段自动补全建议
8. 提供字段提取质量评分
9. 支持增量字段更新

---

## 总结

当前的 MCP 工具实现已经功能完整，但在**易用性**和**指导性**方面还有提升空间。

**核心改进方向：**
1. ✅ **明确字段需求** - 通过文档清晰说明29条规则需要哪些字段
2. ✅ **提供调用指引** - 为Dify Agent提供详细的Prompt模板
3. ⏭️ **增强参数结构** - 支持多文档场景，清晰的字段来源
4. ⏭️ **字段验证** - 在规则执行前验证字段完整性和格式

**当前状态：**
- 任务5.12的基础功能：✅ 100%完成
- 易用性优化：✅ 文档完成，⏭️ 代码待优化

**建议下一步：**
1. 先使用当前实现进行端到端测试
2. 根据实际使用反馈，决定是否需要代码层面的优化
3. 重点完善Dify Agent的Prompt工程，这可能比代码修改更有效

