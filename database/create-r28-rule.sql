-- 创建 R28 规则：批复与决议关联规则
BEGIN;

-- ============================================================================
-- R28: 决议与批复日期关联校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'resolution_approval_date_check',
    'R28',
    '决议与批复日期关联校验',
    'approval_resolution',
    '校验决议签署日期早于授信批复终审日期，担保合同签署日期早于决议日期',
    28,
    'error',
    true,
    '#resolution_date < #approval_final_date && #guarantee_contract_date < #resolution_date',
    '决议日期、批复日期或担保合同日期的时间顺序不正确',
    '1. 核对决议签署日期\n2. 核对授信批复终审日期\n3. 核对担保合同签署日期\n4. 确认时间顺序：决议日期 < 批复终审日期，担保合同日期 < 决议日期\n5. 检查是否有日期录入错误',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('resolution_approval_date_check', 'contract', 'resolution_date', 'resolution_date', NULL, NULL, NULL, NULL, 1),
    ('resolution_approval_date_check', 'contract', 'guarantee_contract_date', 'guarantee_contract_date', NULL, NULL, NULL, NULL, 2),
    ('resolution_approval_date_check', 'external', NULL, 'approval_final_date', 'credit_system', 'get_approval_info', NULL, 'final_approval_date', 3);

-- 记录规则创建日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
VALUES 
    ('resolution_approval_date_check', 'CREATE', jsonb_build_object('rule_name', '决议与批复日期关联校验', 'severity', 'error', 'enabled', true), 'system', '创建 R28 规则');

COMMIT;

-- 验证创建结果
SELECT rule_id, rule_code, rule_name, category, enabled, severity 
FROM rules 
WHERE rule_code = 'R28';
