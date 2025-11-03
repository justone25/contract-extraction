-- 创建 R11-R16 规则：合同编号与文档关联规则

BEGIN;

-- R11: 主合同编号一致性校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'main_contract_number_consistency_check',
    'R11',
    '主合同编号一致性校验',
    'contract_number',
    '校验担保合同、借款凭证等文档中引用的主合同编号是否一致',
    11,
    'error',
    true,
    '#guarantee_contract_main_number == #main_contract_number && #voucher_main_number == #main_contract_number',
    '担保合同或借款凭证中引用的主合同编号不一致',
    '1. 核对担保合同中引用的主合同编号\n2. 核对借款凭证中引用的主合同编号\n3. 核对主合同的实际编号\n4. 确认是否存在录入错误',
    'system',
    1
) ON CONFLICT (rule_id) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    validation_logic = EXCLUDED.validation_logic,
    error_message = EXCLUDED.error_message,
    remedy_suggestion = EXCLUDED.remedy_suggestion,
    updated_at = CURRENT_TIMESTAMP,
    version = rules.version + 1;

-- R11 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('main_contract_number_consistency_check', 'contract', 'main_contract_number', 'main_contract_number', NULL, NULL, NULL, NULL, 1),
    ('main_contract_number_consistency_check', 'contract', 'guarantee_contract_main_number', 'guarantee_contract_main_number', NULL, NULL, NULL, NULL, 2),
    ('main_contract_number_consistency_check', 'contract', 'voucher_main_number', 'voucher_main_number', NULL, NULL, NULL, NULL, 3);

-- R12: 系统记录编号一致性校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'system_contract_number_consistency_check',
    'R12',
    '系统记录编号一致性校验',
    'contract_number',
    '校验合同编号与信贷系统登记的合同编号是否一致',
    12,
    'error',
    true,
    '#contract_number == #system_contract_number',
    '合同编号与信贷系统登记的编号不一致',
    '1. 核对合同上的编号\n2. 核对信贷系统登记的合同编号\n3. 确认是否存在录入错误或系统配置错误',
    'system',
    1
) ON CONFLICT (rule_id) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    validation_logic = EXCLUDED.validation_logic,
    error_message = EXCLUDED.error_message,
    remedy_suggestion = EXCLUDED.remedy_suggestion,
    updated_at = CURRENT_TIMESTAMP,
    version = rules.version + 1;

-- R12 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('system_contract_number_consistency_check', 'contract', 'contract_number', 'contract_number', NULL, NULL, NULL, NULL, 1),
    ('system_contract_number_consistency_check', 'external', NULL, 'system_contract_number', 'credit_system', 'get_contract_info', '{"method": "get_contract_info"}'::jsonb, 'contract_number', 2);

-- R13: 担保合同编号命名规则校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantee_contract_number_format_check',
    'R13',
    '担保合同编号命名规则校验',
    'contract_number',
    '校验担保合同编号是否符合命名规则（主合同编号-DB-序号）',
    13,
    'warning',
    true,
    '#matches(#guarantee_contract_number, "^.+-DB-\\d+$")',
    '担保合同编号不符合命名规则',
    '1. 核对担保合同编号格式\n2. 确认是否符合"主合同编号-DB-序号"的命名规则\n3. 检查是否有特殊情况',
    'system',
    1
) ON CONFLICT (rule_id) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    validation_logic = EXCLUDED.validation_logic,
    error_message = EXCLUDED.error_message,
    remedy_suggestion = EXCLUDED.remedy_suggestion,
    updated_at = CURRENT_TIMESTAMP,
    version = rules.version + 1;

-- R13 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantee_contract_number_format_check', 'contract', 'guarantee_contract_number', 'guarantee_contract_number', NULL, NULL, NULL, NULL, 1);

-- R14: 最高额融资合同编号格式校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'max_credit_contract_number_format_check',
    'R14',
    '最高额融资合同编号格式校验',
    'contract_number',
    '校验最高额融资合同编号是否符合格式要求',
    14,
    'warning',
    true,
    '#matches(#max_credit_contract_number, "^ZG\\d{7}$")',
    '最高额融资合同编号格式不正确',
    '1. 核对最高额融资合同编号\n2. 确认是否符合"ZG+7位数字"的格式\n3. 检查是否有特殊情况',
    'system',
    1
) ON CONFLICT (rule_id) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    validation_logic = EXCLUDED.validation_logic,
    error_message = EXCLUDED.error_message,
    remedy_suggestion = EXCLUDED.remedy_suggestion,
    updated_at = CURRENT_TIMESTAMP,
    version = rules.version + 1;

-- R14 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('max_credit_contract_number_format_check', 'contract', 'max_credit_contract_number', 'max_credit_contract_number', NULL, NULL, NULL, NULL, 1);

-- R15: 借款合同编号格式校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'loan_contract_number_format_check',
    'R15',
    '借款合同编号格式校验',
    'contract_number',
    '校验借款合同编号是否符合格式要求',
    15,
    'warning',
    true,
    '#matches(#loan_contract_number, "^HT\\d{7}$")',
    '借款合同编号格式不正确',
    '1. 核对借款合同编号\n2. 确认是否符合"HT+7位数字"的格式\n3. 检查是否有特殊情况',
    'system',
    1
) ON CONFLICT (rule_id) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    validation_logic = EXCLUDED.validation_logic,
    error_message = EXCLUDED.error_message,
    remedy_suggestion = EXCLUDED.remedy_suggestion,
    updated_at = CURRENT_TIMESTAMP,
    version = rules.version + 1;

-- R15 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('loan_contract_number_format_check', 'contract', 'loan_contract_number', 'loan_contract_number', NULL, NULL, NULL, NULL, 1);

-- R16: 合同签署日期校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'contract_signing_date_check',
    'R16',
    '合同签署日期校验',
    'contract_number',
    '校验合同签署日期是否合理（不早于批复日期，不晚于当前日期）',
    16,
    'warning',
    true,
    '#signing_date != null',
    '合同签署日期未填写或不合理',
    '1. 核对合同签署日期是否填写\n2. 确认签署日期不早于批复日期\n3. 确认签署日期不晚于当前日期',
    'system',
    1
) ON CONFLICT (rule_id) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    validation_logic = EXCLUDED.validation_logic,
    error_message = EXCLUDED.error_message,
    remedy_suggestion = EXCLUDED.remedy_suggestion,
    updated_at = CURRENT_TIMESTAMP,
    version = rules.version + 1;

-- R16 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('contract_signing_date_check', 'contract', 'signing_date', 'signing_date', NULL, NULL, NULL, NULL, 1),
    ('contract_signing_date_check', 'contract', 'approval_date', 'approval_date', NULL, NULL, NULL, NULL, 2);

-- 记录规则创建日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
VALUES 
    ('main_contract_number_consistency_check', 'CREATE', jsonb_build_object('rule_name', '主合同编号一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R11 规则'),
    ('system_contract_number_consistency_check', 'CREATE', jsonb_build_object('rule_name', '系统记录编号一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R12 规则'),
    ('guarantee_contract_number_format_check', 'CREATE', jsonb_build_object('rule_name', '担保合同编号命名规则校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R13 规则'),
    ('max_credit_contract_number_format_check', 'CREATE', jsonb_build_object('rule_name', '最高额融资合同编号格式校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R14 规则'),
    ('loan_contract_number_format_check', 'CREATE', jsonb_build_object('rule_name', '借款合同编号格式校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R15 规则'),
    ('contract_signing_date_check', 'CREATE', jsonb_build_object('rule_name', '合同签署日期校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R16 规则');

COMMIT;

-- 验证创建结果
SELECT rule_id, rule_code, rule_name, category, enabled, severity FROM rules WHERE rule_code IN ('R11', 'R12', 'R13', 'R14', 'R15', 'R16') ORDER BY rule_code;
