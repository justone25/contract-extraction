# 29 条规则字段依赖清单

## ⚠️ 场景范围说明

**当前场景（R1-R20）**：多合同关键字段自动提取与比对

- ✅ R1-R20：已实现，当前系统支持

**下一场景（R21-R29）**：法律文本之间勾稽关系校验

- ⏸️ R21-R29：不在当前支持范围，等待下一场景功能上线

---

### 1. 金额类字段（Amount Fields）

| 字段名               | 来源文档        | 数据源          | 规则依赖 |
| -------------------- | --------------- | --------------- | -------- |
| `loan_amount`        | 借款合同 2.2 款 | field_extractor | R1, R24  |
| `voucher_amount`     | 借款凭证        | field_extractor | R1       |
| `quota_usage_amount` | -               | credit_system   | R1       |
| `guarantee_amount`   | 担保合同        | field_extractor | R24      |
| `withdrawal_amount`  | 提款申请书      | field_extractor | R9       |

### 2. 期限/日期类字段（Date/Term Fields）

| 字段名                     | 来源文档        | 数据源          | 规则依赖 |
| -------------------------- | --------------- | --------------- | -------- |
| `loan_term`                | 借款合同 4.1 款 | field_extractor | R2, R3   |
| `maturity_date`            | 借款合同        | field_extractor | R2, R3   |
| `contract_sign_date`       | 借款合同        | field_extractor | R16, R28 |
| `guarantee_sign_date`      | 担保合同        | field_extractor | R28      |
| `decision_date`            | 决议            | field_extractor | R28      |
| `approval_final_date`      | 授信批复        | field_extractor | R28      |
| `guarantee_start_date`     | 担保合同        | field_extractor | R25, R27 |
| `guarantee_end_date`       | 担保合同        | field_extractor | R25, R27 |
| `withdrawal_issue_date`    | 提款申请书      | field_extractor | R10      |
| `withdrawal_maturity_date` | 提款申请书      | field_extractor | R10      |
| `system_maturity_date`     | -               | credit_system   | R2, R3   |
| `system_loan_term`         | -               | credit_system   | R3       |

### 3. 利率类字段（Interest Rate Fields）

| 字段名                     | 来源文档              | 数据源          | 规则依赖 |
| -------------------------- | --------------------- | --------------- | -------- |
| `interest_rate`            | 借款合同 5.1 款       | field_extractor | R6, R7   |
| `rate_type`                | 借款合同（固定/浮动） | field_extractor | R6       |
| `voucher_interest_rate`    | 借款凭证              | field_extractor | R7       |
| `withdrawal_interest_rate` | 提款申请书            | field_extractor | R8       |
| `system_pricing_rate`      | -                     | credit_system   | R6, R7   |
| `system_pricing_method`    | -                     | credit_system   | R6       |

### 4. 还款计划类字段（Repayment Fields）

| 字段名                           | 来源文档        | 数据源          | 规则依赖 |
| -------------------------------- | --------------- | --------------- | -------- |
| `repayment_method`               | 借款合同 4.3 款 | field_extractor | R4       |
| `first_repayment_flag`           | -               | credit_system   | R5       |
| `interest_calculation_frequency` | -               | credit_system   | R5       |
| `installment_plan`               | -               | credit_system   | R4, R5   |
| `system_repayment_type`          | -               | credit_system   | R4       |

### 5. 合同编号类字段（Contract Number Fields）

| 字段名                      | 来源文档       | 数据源          | 规则依赖      |
| --------------------------- | -------------- | --------------- | ------------- |
| `contract_number`           | 借款合同       | field_extractor | R11, R12, R15 |
| `guarantee_contract_number` | 担保合同       | field_extractor | R13           |
| `financing_contract_number` | 最高额融资合同 | field_extractor | R14, R15      |
| `withdrawal_contract_ref`   | 提款申请书     | field_extractor | R11           |
| `system_contract_number`    | -              | credit_system   | R11, R12      |
| `system_financing_number`   | -              | credit_system   | R14, R15      |

### 6. 担保人信息类字段（Guarantor Fields）

| 字段名                         | 来源文档        | 数据源          | 规则依赖 |
| ------------------------------ | --------------- | --------------- | -------- |
| `guarantor_name`               | 担保合同        | field_extractor | R17, R26 |
| `guarantor_id_number`          | 担保合同        | field_extractor | R19      |
| `guarantor_legal_rep`          | 担保合同        | field_extractor | R19      |
| `business_license_number`      | 担保合同        | field_extractor | R18      |
| `company_seal_info`            | 担保合同（OCR） | field_extractor | R20      |
| `approval_guarantor_list`      | 授信批复        | field_extractor | R17, R26 |
| `enterprise_approval_date`     | -               | enterprise_info | R18      |
| `enterprise_status`            | -               | enterprise_info | R18      |
| `enterprise_registration_info` | -               | enterprise_info | R20      |
| `id_verification_result`       | -               | identity_check  | R19      |

### 7. 抵押/质押信息类字段（Collateral Fields）

| 字段名                        | 来源文档 | 数据源          | 规则依赖 |
| ----------------------------- | -------- | --------------- | -------- |
| `mortgage_certificate_number` | 抵押合同 | field_extractor | R22      |
| `mortgage_registration_date`  | 抵押合同 | field_extractor | R22      |
| `pledge_certificate_number`   | 质押合同 | field_extractor | R23      |
| `pledge_item_info`            | 质押合同 | field_extractor | R23      |
| `system_mortgage_info`        | -        | credit_system   | R22      |
| `system_pledge_info`          | -        | credit_system   | R23      |

### 8. 担保范围类字段（Guarantee Scope Fields）

| 字段名                      | 来源文档           | 数据源          | 规则依赖 |
| --------------------------- | ------------------ | --------------- | -------- |
| `financing_guarantee_scope` | 最高额融资合同     | field_extractor | R21, R27 |
| `guarantee_contract_scope`  | 保证/抵押/质押合同 | field_extractor | R21      |
| `guarantee_period`          | 担保合同           | field_extractor | R27      |

### 9. 其他约定类字段（Other Terms Fields）

| 字段名                  | 来源文档             | 数据源          | 规则依赖 |
| ----------------------- | -------------------- | --------------- | -------- |
| `other_terms`           | 借款合同 22.5 款     | field_extractor | R29      |
| `loan_purpose`          | 借款合同/提款申请书  | field_extractor | R9, R29  |
| `approval_loan_purpose` | 授信批复             | field_extractor | R29      |
| `old_loan_ref`          | 借款合同（借新还旧） | field_extractor | R29      |

---

## 规则与字段的映射矩阵

| 规则    | 合同字段数 | 外部系统字段数 | 涉及文档类型                             |
| ------- | ---------- | -------------- | ---------------------------------------- |
| R1      | 2          | 1              | 借款合同、借款凭证                       |
| R2      | 2          | 1              | 借款合同、借款凭证                       |
| R3      | 2          | 1              | 借款合同、借款凭证                       |
| R4      | 1          | 2              | 借款合同                                 |
| R5      | 0          | 3              | -                                        |
| R6      | 2          | 2              | 借款合同                                 |
| R7      | 2          | 1              | 借款合同、借款凭证                       |
| R8      | 2          | 0              | 借款合同、提款申请书                     |
| R9      | 2          | 0              | 借款合同、提款申请书                     |
| R10     | 2          | 2              | 提款申请书                               |
| R11     | 2          | 1              | 借款合同、提款申请书                     |
| R12     | 1          | 1              | 借款合同                                 |
| R13     | 2          | 0              | 借款合同、担保合同                       |
| R14     | 1          | 1              | 最高额融资合同                           |
| R15     | 2          | 1              | 借款合同、最高额融资合同                 |
| R16     | 1          | 1              | 借款合同                                 |
| R17     | 2          | 0              | 担保合同、授信批复                       |
| R18     | 1          | 2              | 担保合同                                 |
| R19     | 2          | 1              | 担保合同                                 |
| R20     | 1          | 1              | 担保合同                                 |
| **R21** | **2+**     | **0**          | **最高额融资合同、担保合同（下一场景）** |
| **R22** | **2**      | **1**          | **抵押合同（下一场景）**                 |
| **R23** | **2**      | **1**          | **质押合同（下一场景）**                 |
| **R24** | **2**      | **0**          | **借款合同、担保合同（下一场景）**       |
| **R25** | **4**      | **0**          | **借款合同、担保合同（下一场景）**       |
| **R26** | **1+**     | **0**          | **授信批复、担保合同（下一场景）**       |
| **R27** | **2**      | **0**          | **最高额融资合同、担保合同（下一场景）** |
| **R28** | **3**      | **0**          | **决议、授信批复、担保合同（下一场景）** |
| **R29** | **3**      | **0**          | **借款合同、授信批复（下一场景）**       |

---

## 文档类型枚举

```
- loan_contract: 借款合同
- guarantee_contract: 担保合同（保证）
- mortgage_contract: 抵押合同
- pledge_contract: 质押合同
- financing_contract: 最高额融资合同
- loan_voucher: 借款凭证
- withdrawal_application: 提款申请书
- resolution: 决议
- credit_approval: 授信批复
```

---

## 外部系统数据结构

### credit_system（信贷系统）

```json
{
  "quota_usage_amount": "number",
  "system_maturity_date": "date",
  "system_loan_term": "number",
  "system_pricing_rate": "number",
  "system_pricing_method": "string",
  "system_repayment_type": "string",
  "first_repayment_flag": "string",
  "interest_calculation_frequency": "string",
  "installment_plan": "array",
  "system_contract_number": "string",
  "system_financing_number": "string",
  "system_mortgage_info": "object",
  "system_pledge_info": "object"
}
```

### enterprise_info（工商信息）

```json
{
  "enterprise_approval_date": "date",
  "enterprise_status": "string",
  "enterprise_registration_info": "object",
  "legal_representative": "string",
  "unified_credit_code": "string"
}
```

### identity_check（身份核查）

```json
{
  "id_verification_result": "boolean",
  "is_blacklisted": "boolean",
  "verification_time": "datetime"
}
```

---

## 核心字段（Core Fields） - 必需

以下字段是大多数规则必需的基础字段：

### 从借款合同提取

- `loan_amount` - 贷款金额（R1, R24）
- `loan_term` - 贷款期限（R2, R3）
- `interest_rate` - 利率（R6, R7）
- `contract_number` - 合同编号（R11, R12, R15）
- `contract_sign_date` - 签署日期（R16, R28）
- `repayment_method` - 还款方式（R4）

### 从信贷系统获取

- `quota_usage_amount` - 额度使用金额（R1）
- `system_pricing_rate` - 系统定价利率（R6, R7）
- `system_contract_number` - 系统合同编号（R11, R12）

---

## 建议的调用顺序

1. **document_ingestor**: 上传所有合同文档
2. **field_extractor**: 按文档类型提取所有字段
3. **run_rules**: 传入提取的字段 + 外部系统数据
4. **report_writer**: 生成差异报告

---

## 字段获取优先级

1. **必需字段（Critical）**: 缺少会导致多条规则无法执行

   - loan_amount, interest_rate, loan_term, contract_number

2. **重要字段（Important）**: 影响部分规则

   - repayment_method, guarantee_amount, guarantor_name

3. **可选字段（Optional）**: 特定规则需要
   - mortgage_certificate_number, pledge_item_info
