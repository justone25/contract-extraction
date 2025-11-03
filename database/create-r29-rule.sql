-- 创建 R29 规则：其他约定事项规则
BEGIN;

-- ============================================================================
-- R29: 其他约定事项与批复用途一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'other_terms_loan_purpose_check',
    'R29',
    '其他约定事项与批复用途一致性校验',
    'other_terms',
    '校验合同22.5"其他事项"条款是否与授信批复贷款用途（如借新还旧）一致且明确对应合同',
    29,
    'warning',
    true,
    '#contains(#other_terms, #loan_purpose) || #loan_purpose == null',
    '合同其他约定事项与批复贷款用途不一致',
    '1. 核对合同22.5条款的其他约定事项\n2. 核对授信批复的贷款用途\n3. 确认是否包含借新还旧等特殊用途\n4. 检查是否明确对应相关合同\n5. 确认条款描述是否完整',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('other_terms_loan_purpose_check', 'contract', 'other_terms', 'other_terms', NULL, NULL, NULL, NULL, 1),
    ('other_terms_loan_purpose_check', 'external', NULL, 'loan_purpose', 'credit_system', 'get_approval_info', NULL, 'loan_purpose', 2);

-- 记录规则创建日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
VALUES 
    ('other_terms_loan_purpose_check', 'CREATE', jsonb_build_object('rule_name', '其他约定事项与批复用途一致性校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R29 规则');

COMMIT;

-- 验证创建结果
SELECT rule_id, rule_code, rule_name, category, enabled, severity 
FROM rules 
WHERE rule_code = 'R29';
