-- 迁移脚本：将规则ID从 R1, R2, R3 改为语义化标识符
-- 执行前请备份数据库

BEGIN;

-- 1. 临时禁用外键约束检查
SET CONSTRAINTS ALL DEFERRED;

-- 2. 更新规则ID映射
-- R1: 金额一致性校验 -> amount_consistency_check
UPDATE rules SET rule_id = 'amount_consistency_check' WHERE rule_id = 'R1';
UPDATE rule_data_sources SET rule_id = 'amount_consistency_check' WHERE rule_id = 'R1';
UPDATE rule_change_log SET rule_id = 'amount_consistency_check' WHERE rule_id = 'R1';
UPDATE rule_execution_stats SET rule_id = 'amount_consistency_check' WHERE rule_id = 'R1';

-- R2: 利率校验 -> interest_rate_consistency_check
UPDATE rules SET rule_id = 'interest_rate_consistency_check' WHERE rule_id = 'R2';
UPDATE rule_data_sources SET rule_id = 'interest_rate_consistency_check' WHERE rule_id = 'R2';
UPDATE rule_change_log SET rule_id = 'interest_rate_consistency_check' WHERE rule_id = 'R2';
UPDATE rule_execution_stats SET rule_id = 'interest_rate_consistency_check' WHERE rule_id = 'R2';

-- R3: 期限校验 -> loan_term_consistency_check
UPDATE rules SET rule_id = 'loan_term_consistency_check' WHERE rule_id = 'R3';
UPDATE rule_data_sources SET rule_id = 'loan_term_consistency_check' WHERE rule_id = 'R3';
UPDATE rule_change_log SET rule_id = 'loan_term_consistency_check' WHERE rule_id = 'R3';
UPDATE rule_execution_stats SET rule_id = 'loan_term_consistency_check' WHERE rule_id = 'R3';

-- 3. 添加规则代码字段（保留原有的 R1, R2, R3 作为显示用）
ALTER TABLE rules ADD COLUMN IF NOT EXISTS rule_code VARCHAR(20);

UPDATE rules SET rule_code = 'R1' WHERE rule_id = 'amount_consistency_check';
UPDATE rules SET rule_code = 'R2' WHERE rule_id = 'interest_rate_consistency_check';
UPDATE rules SET rule_code = 'R3' WHERE rule_id = 'loan_term_consistency_check';

-- 4. 添加规则分类字段
ALTER TABLE rules ADD COLUMN IF NOT EXISTS category VARCHAR(50);

UPDATE rules SET category = 'amount_quota' WHERE rule_id = 'amount_consistency_check';
UPDATE rules SET category = 'interest_pricing' WHERE rule_id = 'interest_rate_consistency_check';
UPDATE rules SET category = 'term_repayment' WHERE rule_id = 'loan_term_consistency_check';

-- 5. 创建索引
CREATE INDEX IF NOT EXISTS idx_rules_rule_code ON rules(rule_code);
CREATE INDEX IF NOT EXISTS idx_rules_category ON rules(category);

COMMIT;

-- 验证迁移结果
SELECT id, rule_id, rule_code, rule_name, category, enabled FROM rules ORDER BY id;
