-- 修复 R13-R15 规则的正则表达式转义问题
BEGIN;

-- R13: 担保合同编号命名规则校验
UPDATE rules 
SET validation_logic = '#matches(#guarantee_contract_number, "^.+-DB-\d+$")'
WHERE rule_code = 'R13';

-- R14: 最高额融资合同编号格式校验
UPDATE rules 
SET validation_logic = '#matches(#max_credit_contract_number, "^ZG\d{7}$")'
WHERE rule_code = 'R14';

-- R15: 借款合同编号格式校验
UPDATE rules 
SET validation_logic = '#matches(#loan_contract_number, "^HT\d{7}$")'
WHERE rule_code = 'R15';

COMMIT;

-- 验证修复结果
SELECT rule_code, validation_logic FROM rules WHERE rule_code IN ('R13', 'R14', 'R15');
