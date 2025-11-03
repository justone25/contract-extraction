# SpEL 辅助函数使用指南

## 概述

规则引擎支持在验证逻辑中使用多种辅助函数，这些函数通过 `SpelFunctionRegistry` 统一管理。

## 为什么需要辅助函数？

SpEL 内置运算符虽然强大，但在某些场景下不够用：

### SpEL 内置运算符（无需辅助函数）

```java
// 相等比较
#a == #b

// 不等比较  
#a != #b

// 数值比较
#a > #b
#a >= #b
#a < #b
#a <= #b

// 逻辑运算
#a && #b
#a || #b
!#a

// 空值检查
#a != null
#a == null
```

### 需要辅助函数的场景

1. **浮点数比较**：直接用 `==` 比较浮点数不可靠
2. **日期处理**：需要解析和比较日期
3. **复杂逻辑**：正则匹配、字符串处理等

## 可用的辅助函数

### 1. compareAmount - 金额比较

**用途**：比较两个金额是否在容差范围内相等

**签名**：`compareAmount(Object, Object, double)`

**参数**：
- `amount1`: 金额1（可以是数字或字符串）
- `amount2`: 金额2（可以是数字或字符串）
- `tolerance`: 容差（允许的误差范围）

**示例**：
```java
// R1: 金额一致性
#compareAmount(#contract_amount, #system_amount, 0.01)

// R2: 利率一致性（更小的容差）
#compareAmount(#contract_rate, #system_rate, 0.0001)
```

**为什么需要**：
```java
// 问题：浮点数精度问题
0.1 + 0.2 == 0.3  // false! (实际是 0.30000000000000004)

// 解决：使用容差比较
compareAmount(0.1 + 0.2, 0.3, 0.0001)  // true
```

### 2. compareDate - 日期比较

**用途**：比较两个日期是否相等

**签名**：`compareDate(String, String)`

**参数**：
- `date1`: 日期1（格式：yyyy-MM-dd）
- `date2`: 日期2（格式：yyyy-MM-dd）

**示例**：
```java
// 比较合同日期
#compareDate(#contract_date, #system_date)

// 示例数据
compareDate("2024-01-15", "2024-01-15")  // true
compareDate("2024-01-15", "2024-01-16")  // false
```

### 3. isDateInRange - 日期范围检查

**用途**：检查日期是否在指定范围内

**签名**：`isDateInRange(String, String, String)`

**参数**：
- `date`: 要检查的日期
- `startDate`: 起始日期
- `endDate`: 结束日期

**示例**：
```java
// R10 改进版：检查提款日期是否在合同有效期内
#withdrawal_date != null && #isDateInRange(#withdrawal_date, #contract_start_date, #contract_end_date)

// 示例数据
isDateInRange("2024-06-15", "2024-01-01", "2024-12-31")  // true
isDateInRange("2025-01-15", "2024-01-01", "2024-12-31")  // false
```

### 4. daysBetween - 日期差值计算

**用途**：计算两个日期之间的天数差

**签名**：`daysBetween(String, String)`

**参数**：
- `date1`: 日期1
- `date2`: 日期2

**返回**：天数差（绝对值），失败返回 -1

**示例**：
```java
// 检查期限是否匹配（允许1天误差）
#daysBetween(#contract_start_date, #contract_end_date) == #contract_term

// 示例数据
daysBetween("2024-01-01", "2024-12-31")  // 365
daysBetween("2024-01-01", "2024-01-31")  // 30
```

### 5. matches - 正则表达式匹配

**用途**：检查字符串是否匹配正则表达式

**签名**：`matches(String, String)`

**参数**：
- `text`: 要检查的文本
- `pattern`: 正则表达式

**示例**：
```java
// 检查合同编号格式
#matches(#contract_number, '^HT\\d{7}$')

// 检查手机号格式
#matches(#phone, '^1[3-9]\\d{9}$')

// 示例数据
matches("HT2024001", "^HT\\d{7}$")  // true
matches("ABC123", "^HT\\d{7}$")     // false
```

### 6. contains - 字符串包含检查

**用途**：检查字符串是否包含子字符串

**签名**：`contains(String, String)`

**参数**：
- `text`: 文本
- `substring`: 子字符串

**示例**：
```java
// 检查用途描述是否包含关键词
#contains(#loan_purpose, '流动资金')

// 示例数据
contains("流动资金周转", "流动资金")  // true
contains("固定资产投资", "流动资金")  // false
```

## 实际规则示例

### 当前 10 条规则的分类

#### 使用辅助函数的规则

**R1 - 金额一致性**：
```java
#compareAmount(#contract_amount, #system_amount, 0.01) && 
#compareAmount(#contract_amount, #voucher_amount, 0.01)
```

**R2 - 利率一致性**：
```java
#compareAmount(#contract_rate, #system_rate, 0.0001)
```

**R7 - 凭证利率一致性**：
```java
#compareAmount(#voucher_rate, #system_rate, 0.0001)
```

**R8 - 提款利率一致性**：
```java
#compareAmount(#withdrawal_rate, #contract_rate, 0.0001)
```

#### 仅使用内置运算符的规则

**R3 - 期限一致性**：
```java
#contract_term == #system_term
```

**R4 - 还款方式一致性**：
```java
#contract_repayment_method == #system_repayment_method
```

**R5 - 首期还款日期**：
```java
#contract_first_repayment_date == #system_first_repayment_date
```

**R6 - 利率类型一致性**：
```java
#contract_rate_type == #system_rate_type
```

**R9 - 提款金额和用途**：
```java
#withdrawal_amount <= #contract_amount && #withdrawal_purpose != null
```

**R10 - 提款日期**：
```java
#withdrawal_date != null
```

## 如何添加新的辅助函数

### 步骤 1: 在 HelperFunctions 类中实现

```java
public static class HelperFunctions {
    
    /**
     * 新函数：检查金额是否在范围内
     */
    public static boolean isAmountInRange(Object amount, double min, double max) {
        if (amount == null) {
            return false;
        }
        
        try {
            double value = Double.parseDouble(amount.toString());
            return value >= min && value <= max;
        } catch (NumberFormatException e) {
            return false;
        }
    }
}
```

### 步骤 2: 在 registerAllFunctions 中注册

```java
private void registerAllFunctions() {
    try {
        // ... 其他函数 ...
        
        // 注册新函数
        registerFunction("isAmountInRange",
            HelperFunctions.class.getDeclaredMethod("isAmountInRange", 
                Object.class, double.class, double.class));
                
    } catch (NoSuchMethodException e) {
        log.error("Failed to register SpEL functions", e);
    }
}
```

### 步骤 3: 在规则中使用

```sql
INSERT INTO rules (rule_id, validation_logic, ...)
VALUES (
    'amount_range_check',
    '#isAmountInRange(#loan_amount, 100000, 10000000)',
    ...
);
```

## 性能考虑

### 函数注册开销

- 所有函数在服务启动时一次性注册
- 每次规则执行时，所有函数都会注册到 SpEL 上下文
- 开销很小（毫秒级），可以忽略

### 优化建议

如果未来函数数量很多（>50个），可以考虑：

1. **按需注册**：根据规则使用的函数动态注册
2. **函数分组**：按类别（数值、日期、字符串）分组注册
3. **缓存上下文**：复用已配置的 SpEL 上下文

## 常见问题

### Q1: 为什么不直接用 Java 代码写规则？

**A**: 数据库驱动的规则引擎优势：
- 无需重新编译和部署
- 支持热更新
- 业务人员可以配置
- 便于版本管理和审计

### Q2: SpEL 表达式的性能如何？

**A**: 
- 解析开销：首次解析有开销，但可以缓存
- 执行开销：接近原生 Java 代码
- 对于规则引擎场景，性能完全够用

### Q3: 如何调试 SpEL 表达式？

**A**: 
- 查看 `executionSteps` 了解执行过程
- 查看 `dataSourceValues` 了解变量值
- 查看 `expressionResult` 了解最终结果

示例：
```json
{
  "executionSteps": [
    "设置变量 #contract_amount = 1000000",
    "设置变量 #system_amount = 1200000",
    "注册辅助函数: compareAmount, compareDate, ...",
    "执行验证逻辑: #compareAmount(#contract_amount, #system_amount, 0.01)",
    "表达式计算结果: false"
  ]
}
```

## 总结

- **内置运算符**：用于简单比较（==, !=, <, >, &&, ||）
- **辅助函数**：用于复杂逻辑（浮点数比较、日期处理、正则匹配）
- **扩展性**：通过 `SpelFunctionRegistry` 统一管理，易于添加新函数
- **灵活性**：规则存储在数据库，支持动态配置和热更新
