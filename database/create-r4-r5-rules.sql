-- 创建 R4 和 R5 规则

BEGIN;

-- R4: 还款方式一致性校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'repayment_method_consistency_check',
    'R4',
    '还款方式一致性校验',
    'term_repayment',
    '校验合同还款方式与信贷系统还款计划中的还款方式是否一致',
    4,
    'error',
    true,
    '#contract_repayment_method == #system_repayment_method',
    '借款合同还款方式与信贷系统还款计划不一致',
    '1. 核对借款合同约定的还款方式\n2. 核对信贷系统还款计划中的还款方式\n3. 确认是否存在录入错误或系统配置错误',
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

-- R4 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('repayment_method_consistency_check', 'contract', 'repayment_method', 'contract_repayment_method', NULL, NULL, NULL, NULL, 1),
    ('repayment_method_consistency_check', 'external', NULL, 'system_repayment_method', 'credit_system', 'get_repayment_plan', '{"method": "get_repayment_plan"}'::jsonb, 'repayment_method', 2)
ON CONFLICT (rule_id, alias) DO UPDATE SET
    source_type = EXCLUDED.source_type,
    field_name = EXCLUDED.field_name,
    system_name = EXCLUDED.system_name,
    method_name = EXCLUDED.method_name,
    params = EXCLUDED.params,
    extract_field = EXCLUDED.extract_field,
    sort_order = EXCLUDED.sort_order;

-- R5: 首期还款日期校验
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'first_repayment_date_check',
    'R5',
    '首期还款日期校验',
    'term_repayment',
    '校验合同首期还款日期与信贷系统还款计划中的首期还款日期是否一致',
    5,
    'error',
    true,
    '#contract_first_repayment_date == #system_first_repayment_date',
    '借款合同首期还款日期与信贷系统还款计划不一致',
    '1. 核对借款合同约定的首期还款日期\n2. 核对信贷系统还款计划中的首期还款日期\n3. 确认日期计算是否正确',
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

-- R5 数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('first_repayment_date_check', 'contract', 'first_repayment_date', 'contract_first_repayment_date', NULL, NULL, NULL, NULL, 1),
    ('first_repayment_date_check', 'external', NULL, 'system_first_repayment_date', 'credit_system', 'get_repayment_plan', '{"method": "get_repayment_plan"}'::jsonb, 'repayment_date', 2)
ON CONFLICT (rule_id, alias) DO UPDATE SET
    source_type = EXCLUDED.source_type,
    field_name = EXCLUDED.field_name,
    system_name = EXCLUDED.system_name,
    method_name = EXCLUDED.method_name,
    params = EXCLUDED.params,
    extract_field = EXCLUDED.extract_field,
    sort_order = EXCLUDED.sort_order;

-- 记录规则创建日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
VALUES 
    ('repayment_method_consistency_check', 'CREATE', jsonb_build_object('rule_name', '还款方式一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R4 规则'),
    ('first_repayment_date_check', 'CREATE', jsonb_build_object('rule_name', '首期还款日期校验', 'severity', 'error', 'enabled', true), 'system', '创建 R5 规则');

COMMIT;

-- 验证创建结果
SELECT rule_id, rule_code, rule_name, category, enabled FROM rules WHERE rule_code IN ('R4', 'R5') ORDER BY rule_code;
