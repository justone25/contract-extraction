-- 规则引擎数据库初始化脚本
-- 创建规则管理相关表并初始化数据

-- 1. 规则主表
CREATE TABLE IF NOT EXISTS rules (
    id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) UNIQUE NOT NULL,
    rule_name VARCHAR(200) NOT NULL,
    description TEXT,
    priority INTEGER NOT NULL DEFAULT 100,
    severity VARCHAR(20) NOT NULL DEFAULT 'error',
    enabled BOOLEAN NOT NULL DEFAULT true,
    validation_logic TEXT NOT NULL,
    error_message TEXT,
    remedy_suggestion TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100),
    updated_by VARCHAR(100),
    version INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX idx_rules_rule_id ON rules(rule_id);
CREATE INDEX idx_rules_enabled ON rules(enabled);
CREATE INDEX idx_rules_priority ON rules(priority);

-- 2. 规则数据源表
CREATE TABLE IF NOT EXISTS rule_data_sources (
    id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    field_name VARCHAR(100),
    alias VARCHAR(100) NOT NULL,
    system_name VARCHAR(100),
    method_name VARCHAR(100),
    params JSONB,
    extract_field VARCHAR(100),
    sort_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (rule_id) REFERENCES rules(rule_id) ON DELETE CASCADE
);

CREATE INDEX idx_rule_data_sources_rule_id ON rule_data_sources(rule_id);

-- 3. 规则变更日志表
CREATE TABLE IF NOT EXISTS rule_change_log (
    id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) NOT NULL,
    action VARCHAR(20) NOT NULL,
    old_value JSONB,
    new_value JSONB,
    changed_by VARCHAR(100),
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    change_reason TEXT
);

CREATE INDEX idx_rule_change_log_rule_id ON rule_change_log(rule_id);
CREATE INDEX idx_rule_change_log_changed_at ON rule_change_log(changed_at);

-- 4. 规则执行统计表
CREATE TABLE IF NOT EXISTS rule_execution_stats (
    id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) NOT NULL,
    execution_date DATE NOT NULL,
    total_executions INTEGER NOT NULL DEFAULT 0,
    passed_count INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    avg_execution_time_ms INTEGER,
    UNIQUE(rule_id, execution_date)
);
