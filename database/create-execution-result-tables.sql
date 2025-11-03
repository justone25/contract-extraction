-- 创建规则执行结果相关表
BEGIN;

-- ============================================================================
-- 1. 规则执行批次表（记录每次批量执行）
-- ============================================================================
CREATE TABLE IF NOT EXISTS rule_execution_batch (
    id BIGSERIAL PRIMARY KEY,
    batch_id VARCHAR(50) UNIQUE NOT NULL,
    business_id VARCHAR(100) NOT NULL,
    document_type VARCHAR(50),
    total_rules INTEGER NOT NULL DEFAULT 0,
    passed_rules INTEGER NOT NULL DEFAULT 0,
    warning_rules INTEGER NOT NULL DEFAULT 0,
    error_rules INTEGER NOT NULL DEFAULT 0,
    execution_status VARCHAR(20) NOT NULL DEFAULT 'running',
    start_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    duration_ms BIGINT,
    executed_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_execution_batch_batch_id ON rule_execution_batch(batch_id);
CREATE INDEX IF NOT EXISTS idx_execution_batch_business_id ON rule_execution_batch(business_id);
CREATE INDEX IF NOT EXISTS idx_execution_batch_status ON rule_execution_batch(execution_status);
CREATE INDEX IF NOT EXISTS idx_execution_batch_created_at ON rule_execution_batch(created_at);

COMMENT ON TABLE rule_execution_batch IS '规则执行批次表，记录每次批量规则执行的汇总信息';
COMMENT ON COLUMN rule_execution_batch.batch_id IS '批次唯一标识';
COMMENT ON COLUMN rule_execution_batch.business_id IS '业务单据ID';
COMMENT ON COLUMN rule_execution_batch.execution_status IS '执行状态：running, completed, failed';

-- ============================================================================
-- 2. 规则执行结果明细表
-- ============================================================================
CREATE TABLE IF NOT EXISTS rule_execution_result (
    id BIGSERIAL PRIMARY KEY,
    batch_id VARCHAR(50) NOT NULL,
    rule_id VARCHAR(50) NOT NULL,
    rule_code VARCHAR(20),
    rule_name VARCHAR(200),
    business_id VARCHAR(100) NOT NULL,
    passed BOOLEAN NOT NULL,
    severity VARCHAR(20),
    error_message TEXT,
    remedy_suggestion TEXT,
    execution_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    execution_duration_ms BIGINT,
    input_data JSONB,
    data_source_values JSONB,
    validation_logic TEXT,
    expression_result BOOLEAN,
    execution_steps JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES rule_execution_batch(batch_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_execution_result_batch_id ON rule_execution_result(batch_id);
CREATE INDEX IF NOT EXISTS idx_execution_result_rule_id ON rule_execution_result(rule_id);
CREATE INDEX IF NOT EXISTS idx_execution_result_business_id ON rule_execution_result(business_id);
CREATE INDEX IF NOT EXISTS idx_execution_result_passed ON rule_execution_result(passed);
CREATE INDEX IF NOT EXISTS idx_execution_result_severity ON rule_execution_result(severity);
CREATE INDEX IF NOT EXISTS idx_execution_result_created_at ON rule_execution_result(created_at);

COMMENT ON TABLE rule_execution_result IS '规则执行结果明细表，记录每条规则的执行结果';
COMMENT ON COLUMN rule_execution_result.passed IS '规则是否通过';
COMMENT ON COLUMN rule_execution_result.input_data IS '输入数据（JSON格式）';
COMMENT ON COLUMN rule_execution_result.data_source_values IS '数据源值（JSON格式）';

-- ============================================================================
-- 3. 审计日志表
-- ============================================================================
CREATE TABLE IF NOT EXISTS rule_audit_log (
    id BIGSERIAL PRIMARY KEY,
    batch_id VARCHAR(50),
    business_id VARCHAR(100),
    action VARCHAR(50) NOT NULL,
    action_type VARCHAR(20) NOT NULL,
    details JSONB,
    user_id VARCHAR(100),
    ip_address VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_log_batch_id ON rule_audit_log(batch_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_business_id ON rule_audit_log(business_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON rule_audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON rule_audit_log(created_at);

COMMENT ON TABLE rule_audit_log IS '审计日志表，记录所有规则执行相关的操作';
COMMENT ON COLUMN rule_audit_log.action IS '操作名称：execute_rules, save_results, etc.';
COMMENT ON COLUMN rule_audit_log.action_type IS '操作类型：info, warning, error';

COMMIT;

-- 验证表创建
SELECT 
    table_name, 
    (SELECT COUNT(*) FROM information_schema.columns WHERE table_name = t.table_name) as column_count
FROM information_schema.tables t
WHERE table_schema = 'public' 
  AND table_name IN ('rule_execution_batch', 'rule_execution_result', 'rule_audit_log')
ORDER BY table_name;
