-- 创建 R6-R10 规则：利率与定价规则

BEGIN;

-- R6: 固定/浮动利率类型一致性校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'rate_type_consistency_check',
    'R6',
    '利率类型一致性校验',
    'rate_pricing',
    '校验借款合同利率类型（固定/浮动）与信贷系统定价结果中的利率类型是否一致',
    6,
    'error',
    true,
    '#contract_rate_type == #system_rate_type',
    '借款合同利率类型与信贷系统定价结果不一致',
    '1. 核对借款合同约定的利率类型（固定利率/浮动利率）\n2. 核对信贷系统定价结果中的利率类型\n3. 确认是否存在录入错误或系统配置错误',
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

-- R6 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('rate_type_consistency_check', 'contract', 'rate_type', 'contract_rate_type', NULL, NULL, NULL, NULL, 1),
    ('rate_type_consistency_check', 'external', NULL, 'system_rate_type', 'credit_system', 'get_pricing_info', '{"method": "get_pricing_info"}'::jsonb, 'rate_type', 2);

-- R7: 借款凭证利率与系统定价一致性校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'voucher_rate_consistency_check',
    'R7',
    '借款凭证利率一致性校验',
    'rate_pricing',
    '校验借款凭证利率与信贷系统定价结果是否一致',
    7,
    'error',
    true,
    '#compareAmount(#voucher_rate, #system_rate, 0.0001)',
    '借款凭证利率与信贷系统定价结果不一致',
    '1. 核对借款凭证记载的利率\n2. 核对信贷系统定价结果\n3. 确认是否有利率调整或录入错误',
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

-- R7 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('voucher_rate_consistency_check', 'contract', 'voucher_interest_rate', 'voucher_rate', NULL, NULL, NULL, NULL, 1),
    ('voucher_rate_consistency_check', 'external', NULL, 'system_rate', 'credit_system', 'get_pricing_info', '{"method": "get_pricing_info"}'::jsonb, 'final_rate', 2);

-- R8: 提款申请书利率与主合同一致性校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'withdrawal_rate_consistency_check',
    'R8',
    '提款申请书利率一致性校验',
    'rate_pricing',
    '校验提款申请书利率与主合同利率是否一致',
    8,
    'error',
    true,
    '#compareAmount(#withdrawal_rate, #contract_rate, 0.0001)',
    '提款申请书利率与主合同利率不一致',
    '1. 核对提款申请书记载的利率\n2. 核对主合同约定的利率\n3. 确认是否存在利率调整或录入错误',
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

-- R8 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('withdrawal_rate_consistency_check', 'contract', 'withdrawal_application_rate', 'withdrawal_rate', NULL, NULL, NULL, NULL, 1),
    ('withdrawal_rate_consistency_check', 'contract', 'interest_rate', 'contract_rate', NULL, NULL, NULL, NULL, 2);

-- R9: 提款申请书金额和用途校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'withdrawal_amount_purpose_check',
    'R9',
    '提款申请书金额和用途校验',
    'rate_pricing',
    '校验提款申请书金额不超过主合同金额，且用途与批复一致',
    9,
    'error',
    true,
    '#withdrawal_amount <= #contract_amount && #withdrawal_purpose != null',
    '提款申请书金额超过主合同金额或用途未填写',
    '1. 核对提款申请书金额是否超过主合同约定金额\n2. 核对提款申请书用途是否填写\n3. 确认用途是否与批复一致',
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

-- R9 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('withdrawal_amount_purpose_check', 'contract', 'withdrawal_application_amount', 'withdrawal_amount', NULL, NULL, NULL, NULL, 1),
    ('withdrawal_amount_purpose_check', 'contract', 'loan_amount', 'contract_amount', NULL, NULL, NULL, NULL, 2),
    ('withdrawal_amount_purpose_check', 'contract', 'withdrawal_application_purpose', 'withdrawal_purpose', NULL, NULL, NULL, NULL, 3);

-- R10: 提款申请书日期校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'withdrawal_date_check',
    'R10',
    '提款申请书日期校验',
    'rate_pricing',
    '校验提款申请书日期在主合同有效期内',
    10,
    'warning',
    true,
    '#withdrawal_date != null',
    '提款申请书日期未填写或不在合同有效期内',
    '1. 核对提款申请书日期是否填写\n2. 确认日期是否在主合同起始日期和到期日期之间\n3. 检查日期格式是否正确',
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

-- R10 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('withdrawal_date_check', 'contract', 'withdrawal_application_date', 'withdrawal_date', NULL, NULL, NULL, NULL, 1),
    ('withdrawal_date_check', 'contract', 'start_date', 'contract_start_date', NULL, NULL, NULL, NULL, 2),
    ('withdrawal_date_check', 'contract', 'end_date', 'contract_end_date', NULL, NULL, NULL, NULL, 3);

-- 记录规则创建日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
VALUES 
    ('rate_type_consistency_check', 'CREATE', jsonb_build_object('rule_name', '利率类型一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R6 规则'),
    ('voucher_rate_consistency_check', 'CREATE', jsonb_build_object('rule_name', '借款凭证利率一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R7 规则'),
    ('withdrawal_rate_consistency_check', 'CREATE', jsonb_build_object('rule_name', '提款申请书利率一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R8 规则'),
    ('withdrawal_amount_purpose_check', 'CREATE', jsonb_build_object('rule_name', '提款申请书金额和用途校验', 'severity', 'error', 'enabled', true), 'system', '创建 R9 规则'),
    ('withdrawal_date_check', 'CREATE', jsonb_build_object('rule_name', '提款申请书日期校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R10 规则');

COMMIT;

-- 验证创建结果
SELECT rule_id, rule_code, rule_name, category, enabled, severity FROM rules WHERE rule_code IN ('R6', 'R7', 'R8', 'R9', 'R10') ORDER BY rule_code;
