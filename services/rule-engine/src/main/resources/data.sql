-- 初始化规则数据
-- 使用 ON CONFLICT DO NOTHING 避免重复插入

-- R1: 金额一致性校验
INSERT INTO rules (rule_id, rule_name, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by)
VALUES (
    'R1',
    '金额一致性校验',
    '借款合同2.2款贷款金额 vs 信贷系统额度使用金额 vs 借款凭证金额',
    1,
    'error',
    true,
    '#contract_amount == #system_amount && #contract_amount == #voucher_amount',
    '借款合同金额与信贷系统/借款凭证不一致',
    E'1. 核对借款合同2.2款记载的贷款金额\n2. 核对信贷系统额度使用记录\n3. 核对借款凭证记载的金额\n4. 确认是否存在录入错误',
    'system'
) ON CONFLICT (rule_id) DO NOTHING;

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, sort_order)
VALUES 
    ('R1', 'contract', 'loan_amount', 'contract_amount', 1),
    ('R1', 'contract', 'voucher_amount', 'voucher_amount', 3)
ON CONFLICT (rule_id, alias) DO NOTHING;

INSERT INTO rule_data_sources (rule_id, source_type, system_name, params, extract_field, alias, sort_order)
VALUES ('R1', 'external', 'credit_system', '{"method": "get_quota_info"}'::jsonb, 'quota_usage_amount', 'system_amount', 2)
ON CONFLICT (rule_id, alias) DO NOTHING;

-- R2: 利率校验
INSERT INTO rules (rule_id, rule_name, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by)
VALUES (
    'R2',
    '利率校验',
    '借款合同利率 vs 信贷系统定价结果',
    2,
    'error',
    true,
    '#compareAmount(#contract_rate, #system_rate, 0.0001)',
    '借款合同利率与信贷系统定价结果不一致',
    E'1. 核对借款合同记载的利率\n2. 核对信贷系统定价结果\n3. 确认是否有利率调整\n4. 检查利率格式是否正确（年利率/月利率）',
    'system'
) ON CONFLICT (rule_id) DO NOTHING;

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, sort_order)
VALUES ('R2', 'contract', 'interest_rate', 'contract_rate', 1)
ON CONFLICT (rule_id, alias) DO NOTHING;

INSERT INTO rule_data_sources (rule_id, source_type, system_name, params, extract_field, alias, sort_order)
VALUES ('R2', 'external', 'credit_system', '{"method": "get_pricing_info"}'::jsonb, 'final_rate', 'system_rate', 2)
ON CONFLICT (rule_id, alias) DO NOTHING;

-- R3: 期限校验
INSERT INTO rules (rule_id, rule_name, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by)
VALUES (
    'R3',
    '期限校验',
    '借款合同期限 vs 信贷系统期限',
    3,
    'error',
    true,
    '#contract_term == #system_term',
    '借款合同期限与信贷系统不一致',
    E'1. 核对借款合同记载的期限\n2. 核对信贷系统登记的期限\n3. 确认期限单位是否一致（天/月/年）\n4. 检查是否有期限调整',
    'system'
) ON CONFLICT (rule_id) DO NOTHING;

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, sort_order)
VALUES ('R3', 'contract', 'loan_term', 'contract_term', 1)
ON CONFLICT (rule_id, alias) DO NOTHING;

INSERT INTO rule_data_sources (rule_id, source_type, system_name, params, extract_field, alias, sort_order)
VALUES ('R3', 'external', 'credit_system', '{"method": "get_contract_info"}'::jsonb, 'loan_term', 'system_term', 2)
ON CONFLICT (rule_id, alias) DO NOTHING;

-- 记录初始化日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
SELECT r.rule_id, 'CREATE', to_jsonb(r.*), 'system', '系统初始化'
FROM rules r
WHERE r.created_by = 'system'
  AND NOT EXISTS (
    SELECT 1 FROM rule_change_log rcl 
    WHERE rcl.rule_id = r.rule_id AND rcl.action = 'CREATE'
  );
