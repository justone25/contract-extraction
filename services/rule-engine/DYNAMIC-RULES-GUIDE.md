# 动态规则系统使用指南

## 概述

规则引擎采用**基于配置的动态规则系统**，规则完全由 YAML 配置文件定义，无需编写 Java 代码。

## 核心优势

✅ **动态配置** - 规则由 YAML 文件定义，无需编写代码  
✅ **热更新** - 支持运行时重新加载规则  
✅ **易于维护** - 规则集中管理，修改方便  
✅ **业务友好** - 业务人员可以通过配置文件管理规则  
✅ **可扩展** - 轻松添加新规则，只需创建新的 YAML 文件  

## 规则配置文件位置

```
src/main/resources/rules/
├── R1-amount-consistency.yaml
├── R2-interest-rate-check.yaml
├── R3-term-validation.yaml
└── ...
```

## 规则配置结构

### 基本结构

```yaml
rule_id: "R1"                    # 规则唯一标识
name: "规则名称"                  # 规则显示名称
description: "规则描述"           # 详细描述
priority: 1                      # 优先级（数字越小优先级越高）
severity: "error"                # 严重级别: error/warning/info
enabled: true                    # 是否启用

data_sources:                    # 数据源配置
  - source: "contract"           # 数据源类型
    field: "field_name"          # 字段名
    alias: "alias_name"          # 别名（用于表达式中引用）

validation_logic: "表达式"        # 规则逻辑（SpEL 表达式）

error_message: "错误消息"         # 校验失败时的消息

remedy_suggestion: "整改建议"     # 整改建议
```

### 数据源类型

#### 1. 合同字段数据源

从提取的合同字段中获取数据：

```yaml
data_sources:
  - source: "contract"
    field: "loan_amount"         # 字段名
    alias: "contract_amount"     # 别名
```

#### 2. 外部系统数据源

从外部系统（如信贷系统）获取数据：

```yaml
data_sources:
  - source: "external"
    system: "credit_system"      # 系统名称
    method: "get_quota_info"     # 方法名（可选）
    params:                      # 参数
      business_id: "${businessId}"
    extract_field: "quota_usage_amount"  # 提取的字段
    alias: "system_amount"       # 别名
```

支持的外部系统：
- `credit_system` - 信贷系统
- `enterprise_info` - 企业信息系统
- `identity_check` - 身份核查系统

## 规则表达式语法

使用 Spring Expression Language (SpEL) 编写规则逻辑。

### 基本比较

```yaml
# 相等比较
validation_logic: "#field1 == #field2"

# 不等比较
validation_logic: "#field1 != #field2"

# 大小比较
validation_logic: "#field1 > #field2"
validation_logic: "#field1 >= #field2"
validation_logic: "#field1 < #field2"
validation_logic: "#field1 <= #field2"
```

### 逻辑运算

```yaml
# 与运算
validation_logic: "#field1 == #field2 && #field3 > 0"

# 或运算
validation_logic: "#field1 == #field2 || #field3 == #field4"

# 非运算
validation_logic: "!#field1"
```

### 辅助函数

#### equals - 对象相等比较

```yaml
validation_logic: "#equals(#field1, #field2)"
```

#### compareAmount - 金额比较（带容差）

用于浮点数比较，避免精度问题：

```yaml
# 比较两个金额是否在 0.01 的容差范围内相等
validation_logic: "#compareAmount(#amount1, #amount2, 0.01)"
```

### 复杂表达式

```yaml
# 多条件组合
validation_logic: "(#field1 == #field2) && (#field3 > 0) && (#field4 != null)"

# 嵌套条件
validation_logic: "(#field1 == #field2 || #field1 == #field3) && #field4 > 0"
```

## 完整示例

### 示例 1: 金额一致性校验

```yaml
rule_id: "R1"
name: "金额一致性校验"
description: "借款合同金额 vs 信贷系统金额 vs 借款凭证金额"
priority: 1
severity: "error"
enabled: true

data_sources:
  - source: "contract"
    field: "loan_amount"
    alias: "contract_amount"
  
  - source: "external"
    system: "credit_system"
    params:
      business_id: "${businessId}"
    extract_field: "quota_usage_amount"
    alias: "system_amount"
  
  - source: "contract"
    document_type: "voucher"
    field: "voucher_amount"
    alias: "voucher_amount"

validation_logic: "#contract_amount == #system_amount && #contract_amount == #voucher_amount"

error_message: "借款合同金额与信贷系统/借款凭证不一致"

remedy_suggestion: |
  1. 核对借款合同2.2款记载的贷款金额
  2. 核对信贷系统额度使用记录
  3. 核对借款凭证记载的金额
```

### 示例 2: 利率校验（带容差）

```yaml
rule_id: "R2"
name: "利率校验"
description: "借款合同利率 vs 信贷系统定价结果"
priority: 2
severity: "error"
enabled: true

data_sources:
  - source: "contract"
    field: "interest_rate"
    alias: "contract_rate"
  
  - source: "external"
    system: "credit_system"
    extract_field: "final_rate"
    alias: "system_rate"

# 使用容差 0.0001（即 0.01%）进行浮点数比较
validation_logic: "#compareAmount(#contract_rate, #system_rate, 0.0001)"

error_message: "借款合同利率与信贷系统定价结果不一致"

remedy_suggestion: |
  1. 核对借款合同记载的利率
  2. 核对信贷系统定价结果
  3. 确认是否有利率调整
```

### 示例 3: 范围校验

```yaml
rule_id: "R10"
name: "利率合理性校验"
description: "利率应在合理范围内"
priority: 10
severity: "warning"
enabled: true

data_sources:
  - source: "contract"
    field: "interest_rate"
    alias: "rate"

# 利率应在 0.03 到 0.20 之间（3% - 20%）
validation_logic: "#rate >= 0.03 && #rate <= 0.20"

error_message: "利率超出合理范围（3% - 20%）"

remedy_suggestion: "请检查利率是否正确，确认是否为年利率"
```

## 如何添加新规则

### 步骤 1: 创建配置文件

在 `src/main/resources/rules/` 目录下创建新的 YAML 文件：

```bash
touch src/main/resources/rules/R30-new-rule.yaml
```

### 步骤 2: 编写规则配置

```yaml
rule_id: "R30"
name: "新规则名称"
description: "规则描述"
priority: 30
severity: "warning"
enabled: true

data_sources:
  - source: "contract"
    field: "some_field"
    alias: "field1"

validation_logic: "#field1 != null && #field1 > 0"

error_message: "字段校验失败"

remedy_suggestion: "请检查字段值"
```

### 步骤 3: 重启服务或热更新

**方式 1: 重启服务**
```bash
./mvnw spring-boot:run
```

**方式 2: 热更新（推荐）**
```bash
curl -X POST http://localhost:8082/api/rules/reload
```

### 步骤 4: 验证规则

```bash
# 查看所有规则
curl http://localhost:8082/api/rules

# 查看特定规则
curl http://localhost:8082/api/rules/R30

# 测试规则执行
curl -X POST http://localhost:8082/api/rules/R30/test \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST001",
    "extractedFields": {
      "some_field": 100
    }
  }'
```

## 规则管理 API

### 查看所有规则

```bash
GET /api/rules
```

响应：
```json
{
  "rules": [
    {
      "ruleId": "R1",
      "name": "金额一致性校验",
      "enabled": true,
      "priority": 1,
      "severity": "error"
    },
    ...
  ]
}
```

### 查看特定规则

```bash
GET /api/rules/{ruleId}
```

### 启用/禁用规则

```bash
POST /api/rules/{ruleId}/enable
POST /api/rules/{ruleId}/disable
```

### 重新加载规则

```bash
POST /api/rules/reload
```

### 测试规则

```bash
POST /api/rules/{ruleId}/test
Content-Type: application/json

{
  "businessId": "TEST001",
  "extractedFields": {
    "field1": "value1",
    "field2": "value2"
  }
}
```

## 最佳实践

### 1. 规则命名

- 使用有意义的规则 ID：`R1`, `R2`, `R3`...
- 文件名与规则 ID 对应：`R1-amount-consistency.yaml`
- 规则名称简洁明了：`金额一致性校验`

### 2. 优先级设置

- 关键规则优先级设为 1-10
- 一般规则优先级设为 11-20
- 次要规则优先级设为 21-30

### 3. 严重级别

- `error` - 必须修复的错误
- `warning` - 需要注意的警告
- `info` - 提示信息

### 4. 表达式编写

- 保持表达式简洁
- 使用有意义的别名
- 复杂逻辑拆分为多个规则
- 使用辅助函数处理特殊情况

### 5. 错误消息

- 清晰说明问题
- 提供具体的整改建议
- 包含相关字段的位置信息

## 故障排查

### 规则未生效

1. 检查规则文件是否在正确的目录
2. 检查 YAML 语法是否正确
3. 检查规则是否启用（`enabled: true`）
4. 查看日志中的错误信息

### 表达式执行失败

1. 检查字段别名是否正确（使用 `#` 前缀）
2. 检查数据源配置是否正确
3. 检查表达式语法是否正确
4. 使用测试 API 调试规则

### 数据源获取失败

1. 检查数据源系统是否可用
2. 检查数据源配置是否正确
3. 检查字段名是否匹配
4. 查看日志中的详细错误信息

## 总结

动态规则系统让规则管理变得简单高效：

- ✅ 无需编写代码，只需配置 YAML 文件
- ✅ 支持热更新，无需重启服务
- ✅ 业务人员可以自己管理规则
- ✅ 规则配置可以纳入版本控制
- ✅ 轻松扩展，添加新规则只需几分钟

开始使用动态规则系统，让规则管理更加灵活高效！
