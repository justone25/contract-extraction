-- 创建 R17-R27 规则：担保人与批复一致性规则
BEGIN;

-- ============================================================================
-- R17: 担保人名称与批复一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantor_name_consistency_check',
    'R17',
    '担保人名称与批复一致性校验',
    'guarantor',
    '校验各类担保合同的担保人名称是否与批复通知书一致',
    17,
    'error',
    true,
    '#guarantor_name == #approval_guarantor_name',
    '担保人名称与批复通知书不一致',
    '1. 核对担保合同中的担保人名称\n2. 核对批复通知书中的担保人名称\n3. 确认是否存在录入错误\n4. 检查是否有担保人变更',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantor_name_consistency_check', 'contract', 'guarantor_name', 'guarantor_name', NULL, NULL, NULL, NULL, 1),
    ('guarantor_name_consistency_check', 'external', NULL, 'approval_guarantor_name', 'credit_system', 'get_approval_info', NULL, 'guarantor_name', 2);

-- ============================================================================
-- R18: 营业执照与工商信息一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'business_license_consistency_check',
    'R18',
    '营业执照与工商信息一致性校验',
    'guarantor',
    '校验营业执照信息与国家企业信用信息公示系统的核准日期、登记状态是否一致',
    18,
    'error',
    true,
    '#compareDate(#license_approval_date, #system_approval_date) && #license_status == #system_status',
    '营业执照信息与工商信息系统不一致',
    '1. 核对营业执照上的核准日期\n2. 查询国家企业信用信息公示系统\n3. 确认企业登记状态是否正常\n4. 检查是否有变更登记',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('business_license_consistency_check', 'contract', 'license_approval_date', 'license_approval_date', NULL, NULL, NULL, NULL, 1),
    ('business_license_consistency_check', 'contract', 'license_status', 'license_status', NULL, NULL, NULL, NULL, 2),
    ('business_license_consistency_check', 'external', NULL, 'system_approval_date', 'enterprise_info', 'get_enterprise_info', NULL, 'approval_date', 3),
    ('business_license_consistency_check', 'external', NULL, 'system_status', 'enterprise_info', 'get_enterprise_info', NULL, 'status', 4);

-- ============================================================================
-- R19: 担保人身份证与身份核查系统校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantor_identity_verification_check',
    'R19',
    '担保人身份证与身份核查系统校验',
    'guarantor',
    '校验担保人身份证/法人信息与身份核查系统的有效性',
    19,
    'error',
    true,
    '#identity_valid == true',
    '担保人身份信息无效或与身份核查系统不符',
    '1. 核对担保人身份证号码\n2. 查询身份核查系统\n3. 确认身份证是否有效\n4. 检查法人信息是否准确',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantor_identity_verification_check', 'contract', 'guarantor_id_number', 'guarantor_id_number', NULL, NULL, NULL, NULL, 1),
    ('guarantor_identity_verification_check', 'external', NULL, 'identity_valid', 'identity_check', 'verify_identity', NULL, 'is_valid', 2);

-- ============================================================================
-- R20: 担保合同公章与工商登记信息一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantee_seal_consistency_check',
    'R20',
    '担保合同公章与工商登记信息一致性校验',
    'guarantor',
    '校验担保合同公章与工商登记信息是否一致，识别异常状态',
    20,
    'warning',
    true,
    '#seal_name == #registered_seal_name && #seal_status == "正常"',
    '担保合同公章与工商登记信息不一致或状态异常',
    '1. 核对担保合同上的公章名称\n2. 查询工商登记的公章信息\n3. 确认公章状态是否正常\n4. 检查是否有公章变更或注销',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantee_seal_consistency_check', 'contract', 'seal_name', 'seal_name', NULL, NULL, NULL, NULL, 1),
    ('guarantee_seal_consistency_check', 'contract', 'seal_status', 'seal_status', NULL, NULL, NULL, NULL, 2),
    ('guarantee_seal_consistency_check', 'external', NULL, 'registered_seal_name', 'enterprise_info', 'get_enterprise_info', NULL, 'seal_name', 3);

-- ============================================================================
-- R21: 担保范围一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantee_scope_consistency_check',
    'R21',
    '担保范围一致性校验',
    'guarantor',
    '校验最高额融资合同担保范围与保证/抵押/质押合同担保范围是否一致',
    21,
    'error',
    true,
    '#max_credit_guarantee_scope == #specific_guarantee_scope',
    '最高额融资合同担保范围与具体担保合同不一致',
    '1. 核对最高额融资合同的担保范围\n2. 核对保证/抵押/质押合同的担保范围\n3. 确认担保范围描述是否一致\n4. 检查是否有遗漏或多余的担保项',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantee_scope_consistency_check', 'contract', 'max_credit_guarantee_scope', 'max_credit_guarantee_scope', NULL, NULL, NULL, NULL, 1),
    ('guarantee_scope_consistency_check', 'contract', 'specific_guarantee_scope', 'specific_guarantee_scope', NULL, NULL, NULL, NULL, 2);

-- ============================================================================
-- R22: 抵押物信息校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'mortgage_property_info_check',
    'R22',
    '抵押物信息校验',
    'guarantor',
    '校验抵押物信息（权证号、登记日期）与系统登记是否一致',
    22,
    'error',
    true,
    '#property_certificate_number == #system_certificate_number && #compareDate(#property_registration_date, #system_registration_date)',
    '抵押物信息与系统登记不一致',
    '1. 核对抵押物权证号\n2. 核对抵押登记日期\n3. 查询抵押登记系统\n4. 确认抵押物信息是否准确',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('mortgage_property_info_check', 'contract', 'property_certificate_number', 'property_certificate_number', NULL, NULL, NULL, NULL, 1),
    ('mortgage_property_info_check', 'contract', 'property_registration_date', 'property_registration_date', NULL, NULL, NULL, NULL, 2),
    ('mortgage_property_info_check', 'external', NULL, 'system_certificate_number', 'credit_system', 'get_mortgage_info', NULL, 'certificate_number', 3),
    ('mortgage_property_info_check', 'external', NULL, 'system_registration_date', 'credit_system', 'get_mortgage_info', NULL, 'registration_date', 4);

-- ============================================================================
-- R23: 质押物信息校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'pledge_property_info_check',
    'R23',
    '质押物信息校验',
    'guarantor',
    '校验质押物信息（存单、票据）与系统登记是否一致',
    23,
    'error',
    true,
    '#pledge_certificate_number == #system_pledge_number',
    '质押物信息与系统登记不一致',
    '1. 核对质押物凭证号\n2. 查询质押登记系统\n3. 确认质押物信息是否准确\n4. 检查质押物状态',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('pledge_property_info_check', 'contract', 'pledge_certificate_number', 'pledge_certificate_number', NULL, NULL, NULL, NULL, 1),
    ('pledge_property_info_check', 'external', NULL, 'system_pledge_number', 'credit_system', 'get_pledge_info', NULL, 'certificate_number', 2);

-- ============================================================================
-- R24: 担保金额一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantee_amount_consistency_check',
    'R24',
    '担保金额一致性校验',
    'guarantor',
    '校验担保合同金额/担保责任范围与主合同金额是否一致',
    24,
    'error',
    true,
    '#compareAmount(#guarantee_amount, #main_contract_amount, 0.01)',
    '担保金额与主合同金额不一致',
    '1. 核对担保合同的担保金额\n2. 核对主合同的借款金额\n3. 确认担保责任范围\n4. 检查是否有部分担保的情况',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantee_amount_consistency_check', 'contract', 'guarantee_amount', 'guarantee_amount', NULL, NULL, NULL, NULL, 1),
    ('guarantee_amount_consistency_check', 'contract', 'main_contract_amount', 'main_contract_amount', NULL, NULL, NULL, NULL, 2);

-- ============================================================================
-- R25: 担保期限覆盖校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantee_term_coverage_check',
    'R25',
    '担保期限覆盖校验',
    'guarantor',
    '校验担保合同期限是否覆盖主合同期限',
    25,
    'error',
    true,
    '#guarantee_start_date <= #main_contract_start_date && #guarantee_end_date >= #main_contract_end_date',
    '担保合同期限未完全覆盖主合同期限',
    '1. 核对担保合同的起止日期\n2. 核对主合同的起止日期\n3. 确认担保期限是否足够\n4. 检查是否需要延长担保期限',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantee_term_coverage_check', 'contract', 'guarantee_start_date', 'guarantee_start_date', NULL, NULL, NULL, NULL, 1),
    ('guarantee_term_coverage_check', 'contract', 'guarantee_end_date', 'guarantee_end_date', NULL, NULL, NULL, NULL, 2),
    ('guarantee_term_coverage_check', 'contract', 'main_contract_start_date', 'main_contract_start_date', NULL, NULL, NULL, NULL, 3),
    ('guarantee_term_coverage_check', 'contract', 'main_contract_end_date', 'main_contract_end_date', NULL, NULL, NULL, NULL, 4);

-- ============================================================================
-- R26: 批复担保合同存在性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'approval_guarantee_existence_check',
    'R26',
    '批复担保合同存在性校验',
    'guarantor',
    '校验授信批复列示的担保合同是否均存在且匹配对应担保人',
    26,
    'error',
    true,
    '#listContainsAll(#actual_guarantors, #required_guarantors)',
    '批复要求的担保合同缺失或担保人不匹配',
    '1. 核对批复通知书列示的担保要求\n2. 检查所有担保合同是否齐全\n3. 确认担保人是否与批复一致\n4. 检查是否有遗漏的担保合同',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('approval_guarantee_existence_check', 'contract', 'actual_guarantors', 'actual_guarantors', NULL, NULL, NULL, NULL, 1),
    ('approval_guarantee_existence_check', 'external', NULL, 'required_guarantors', 'credit_system', 'get_approval_info', NULL, 'required_guarantors', 2);

-- ============================================================================
-- R27: 担保期间一致性校验
-- ============================================================================
INSERT INTO rules (rule_id, rule_code, rule_name, category, description, priority, severity, enabled, validation_logic, error_message, remedy_suggestion, created_by, version)
VALUES (
    'guarantee_period_consistency_check',
    'R27',
    '担保期间一致性校验',
    'guarantor',
    '校验最高额融资合同的担保期间与担保合同是否一致',
    27,
    'error',
    true,
    '#compareDate(#max_credit_guarantee_start, #guarantee_start) && #compareDate(#max_credit_guarantee_end, #guarantee_end)',
    '最高额融资合同的担保期间与担保合同不一致',
    '1. 核对最高额融资合同的担保期间\n2. 核对担保合同的担保期间\n3. 确认期间是否一致\n4. 检查是否有期间调整',
    'system',
    1
);

INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('guarantee_period_consistency_check', 'contract', 'max_credit_guarantee_start', 'max_credit_guarantee_start', NULL, NULL, NULL, NULL, 1),
    ('guarantee_period_consistency_check', 'contract', 'max_credit_guarantee_end', 'max_credit_guarantee_end', NULL, NULL, NULL, NULL, 2),
    ('guarantee_period_consistency_check', 'contract', 'guarantee_start', 'guarantee_start', NULL, NULL, NULL, NULL, 3),
    ('guarantee_period_consistency_check', 'contract', 'guarantee_end', 'guarantee_end', NULL, NULL, NULL, NULL, 4);

-- 记录规则创建日志
INSERT INTO rule_change_log (rule_id, action, new_value, changed_by, change_reason)
VALUES 
    ('guarantor_name_consistency_check', 'CREATE', jsonb_build_object('rule_name', '担保人名称与批复一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R17 规则'),
    ('business_license_consistency_check', 'CREATE', jsonb_build_object('rule_name', '营业执照与工商信息一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R18 规则'),
    ('guarantor_identity_verification_check', 'CREATE', jsonb_build_object('rule_name', '担保人身份证与身份核查系统校验', 'severity', 'error', 'enabled', true), 'system', '创建 R19 规则'),
    ('guarantee_seal_consistency_check', 'CREATE', jsonb_build_object('rule_name', '担保合同公章与工商登记信息一致性校验', 'severity', 'warning', 'enabled', true), 'system', '创建 R20 规则'),
    ('guarantee_scope_consistency_check', 'CREATE', jsonb_build_object('rule_name', '担保范围一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R21 规则'),
    ('mortgage_property_info_check', 'CREATE', jsonb_build_object('rule_name', '抵押物信息校验', 'severity', 'error', 'enabled', true), 'system', '创建 R22 规则'),
    ('pledge_property_info_check', 'CREATE', jsonb_build_object('rule_name', '质押物信息校验', 'severity', 'error', 'enabled', true), 'system', '创建 R23 规则'),
    ('guarantee_amount_consistency_check', 'CREATE', jsonb_build_object('rule_name', '担保金额一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R24 规则'),
    ('guarantee_term_coverage_check', 'CREATE', jsonb_build_object('rule_name', '担保期限覆盖校验', 'severity', 'error', 'enabled', true), 'system', '创建 R25 规则'),
    ('approval_guarantee_existence_check', 'CREATE', jsonb_build_object('rule_name', '批复担保合同存在性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R26 规则'),
    ('guarantee_period_consistency_check', 'CREATE', jsonb_build_object('rule_name', '担保期间一致性校验', 'severity', 'error', 'enabled', true), 'system', '创建 R27 规则');

COMMIT;

-- 验证创建结果
SELECT rule_id, rule_code, rule_name, category, enabled, severity 
FROM rules 
WHERE rule_code IN ('R17', 'R18', 'R19', 'R20', 'R21', 'R22', 'R23', 'R24', 'R25', 'R26', 'R27') 
ORDER BY rule_code;
