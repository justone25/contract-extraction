-- 修复 R11 和 R12 规则的字段名和数据源配置
BEGIN;

-- ============================================================================
-- R11: 修复字段名，使其与实际业务字段一致
-- ============================================================================

-- 删除旧的数据源配置
DELETE FROM rule_data_sources WHERE rule_id = 'main_contract_number_consistency_check';

-- 重新插入正确的数据源配置
INSERT INTO rule_data_sources (rule_id, source_type, field_name, alias, system_name, method_name, params, extract_field, sort_order)
VALUES 
    ('main_contract_number_consistency_check', 'contract', 'main_contract_number', 'main_contract_number', NULL, NULL, NULL, NULL, 1),
    ('main_contract_number_consistency_check', 'contract', 'voucher_contract_number', 'voucher_contract_number', NULL, NULL, NULL, NULL, 2),
    ('main_contract_number_consistency_check', 'contract', 'withdrawal_contract_number', 'withdrawal_contract_number', NULL, NULL, NULL, NULL, 3);

-- 更新验证逻辑以使用新的字段名
UPDATE rules 
SET validation_logic = '#main_contract_number == #voucher_contract_number && #main_contract_number == #withdrawal_contract_number'
WHERE rule_id = 'main_contract_number_consistency_check';

-- ============================================================================
-- R12: 保持现有配置（外部数据源问题将在代码层面修复）
-- ============================================================================
-- R12 的配置保持不变，问题将通过修改 RuleExecutionService 来解决

COMMIT;

-- 验证修复结果
SELECT r.rule_code, r.validation_logic 
FROM rules r 
WHERE r.rule_code = 'R11';

SELECT r.rule_code, rds.alias, rds.field_name 
FROM rules r 
JOIN rule_data_sources rds ON r.rule_id = rds.rule_id 
WHERE r.rule_code = 'R11' 
ORDER BY rds.sort_order;
