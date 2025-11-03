-- 多合同关键字段自动提取与比对系统 - 数据库初始化脚本
-- PostgreSQL 15+

-- 创建数据库（如果不存在）
-- CREATE DATABASE contract_db;

-- 连接到数据库
\c contract_db;

-- 启用UUID扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- 1. 合同文档表
-- ============================================
CREATE TABLE IF NOT EXISTS contract_documents (
    id VARCHAR(64) PRIMARY KEY DEFAULT uuid_generate_v4()::TEXT,
    business_id VARCHAR(64) NOT NULL,
    contract_type VARCHAR(50) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    file_hash VARCHAR(64),
    ocr_confidence DECIMAL(3,2),
    upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    upload_user VARCHAR(64),
    status VARCHAR(20) DEFAULT 'processing',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_contract_documents_business_id ON contract_documents(business_id);
CREATE INDEX idx_contract_documents_status ON contract_documents(status);
CREATE INDEX idx_contract_documents_upload_time ON contract_documents(upload_time);

COMMENT ON TABLE contract_documents IS '合同文档表';
COMMENT ON COLUMN contract_documents.id IS '文档ID';
COMMENT ON COLUMN contract_documents.business_id IS '业务编号';
COMMENT ON COLUMN contract_documents.contract_type IS '合同类型';
COMMENT ON COLUMN contract_documents.file_path IS '文件路径';
COMMENT ON COLUMN contract_documents.file_hash IS '文件哈希值';
COMMENT ON COLUMN contract_documents.ocr_confidence IS 'OCR置信度';
COMMENT ON COLUMN contract_documents.status IS '状态: processing/completed/failed';

-- ============================================
-- 2. 提取字段表
-- ============================================
CREATE TABLE IF NOT EXISTS extracted_fields (
    id BIGSERIAL PRIMARY KEY,
    document_id VARCHAR(64) NOT NULL,
    field_name VARCHAR(100) NOT NULL,
    raw_text TEXT,
    standardized_value JSONB,
    confidence DECIMAL(3,2),
    source_location JSONB,
    needs_confirmation BOOLEAN DEFAULT FALSE,
    confirmed_by VARCHAR(64),
    confirmed_at TIMESTAMP,
    extraction_method VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES contract_documents(id) ON DELETE CASCADE
);

CREATE INDEX idx_extracted_fields_document_id ON extracted_fields(document_id);
CREATE INDEX idx_extracted_fields_field_name ON extracted_fields(field_name);
CREATE INDEX idx_extracted_fields_document_field ON extracted_fields(document_id, field_name);
CREATE INDEX idx_extracted_fields_needs_confirmation ON extracted_fields(needs_confirmation);

COMMENT ON TABLE extracted_fields IS '提取字段表';
COMMENT ON COLUMN extracted_fields.document_id IS '文档ID';
COMMENT ON COLUMN extracted_fields.field_name IS '字段名称';
COMMENT ON COLUMN extracted_fields.raw_text IS '原始文本';
COMMENT ON COLUMN extracted_fields.standardized_value IS '标准化值(JSON)';
COMMENT ON COLUMN extracted_fields.confidence IS '置信度';
COMMENT ON COLUMN extracted_fields.source_location IS '原文位置(JSON)';
COMMENT ON COLUMN extracted_fields.needs_confirmation IS '是否需要人工确认';
COMMENT ON COLUMN extracted_fields.extraction_method IS '提取方法: template/llm';

-- ============================================
-- 3. 规则执行结果表
-- ============================================
CREATE TABLE IF NOT EXISTS rule_execution_results (
    id BIGSERIAL PRIMARY KEY,
    business_id VARCHAR(64) NOT NULL,
    rule_id VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    severity VARCHAR(20),
    evidence JSONB,
    message TEXT,
    remedy TEXT,
    execution_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rule_execution_results_business_id ON rule_execution_results(business_id);
CREATE INDEX idx_rule_execution_results_rule_id ON rule_execution_results(rule_id);
CREATE INDEX idx_rule_execution_results_business_rule ON rule_execution_results(business_id, rule_id);
CREATE INDEX idx_rule_execution_results_status ON rule_execution_results(status);
CREATE INDEX idx_rule_execution_results_severity ON rule_execution_results(severity);

COMMENT ON TABLE rule_execution_results IS '规则执行结果表';
COMMENT ON COLUMN rule_execution_results.business_id IS '业务编号';
COMMENT ON COLUMN rule_execution_results.rule_id IS '规则ID';
COMMENT ON COLUMN rule_execution_results.status IS '状态: pass/warn/error';
COMMENT ON COLUMN rule_execution_results.severity IS '严重级别: info/warning/error/critical';
COMMENT ON COLUMN rule_execution_results.evidence IS '证据(JSON)';
COMMENT ON COLUMN rule_execution_results.message IS '错误消息';
COMMENT ON COLUMN rule_execution_results.remedy IS '整改建议';

-- ============================================
-- 4. 校验报告表
-- ============================================
CREATE TABLE IF NOT EXISTS check_reports (
    id VARCHAR(64) PRIMARY KEY DEFAULT uuid_generate_v4()::TEXT,
    business_id VARCHAR(64) NOT NULL UNIQUE,
    total_rules INT,
    passed_rules INT,
    warning_rules INT,
    error_rules INT,
    confirmation_status VARCHAR(30) DEFAULT 'pending_manual_review',
    report_json_url VARCHAR(512),
    report_pdf_url VARCHAR(512),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE INDEX idx_check_reports_business_id ON check_reports(business_id);
CREATE INDEX idx_check_reports_status ON check_reports(confirmation_status);
CREATE INDEX idx_check_reports_created_at ON check_reports(created_at);

COMMENT ON TABLE check_reports IS '校验报告表';
COMMENT ON COLUMN check_reports.business_id IS '业务编号';
COMMENT ON COLUMN check_reports.total_rules IS '总规则数';
COMMENT ON COLUMN check_reports.passed_rules IS '通过规则数';
COMMENT ON COLUMN check_reports.warning_rules IS '警告规则数';
COMMENT ON COLUMN check_reports.error_rules IS '错误规则数';
COMMENT ON COLUMN check_reports.confirmation_status IS '确认状态: pending_manual_review/approved_for_writeback';

-- ============================================
-- 5. 审计日志表
-- ============================================
CREATE TABLE IF NOT EXISTS audit_trails (
    id BIGSERIAL PRIMARY KEY,
    business_id VARCHAR(64) NOT NULL,
    action VARCHAR(50) NOT NULL,
    actor VARCHAR(64),
    details JSONB,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_trails_business_id ON audit_trails(business_id);
CREATE INDEX idx_audit_trails_action ON audit_trails(action);
CREATE INDEX idx_audit_trails_business_time ON audit_trails(business_id, timestamp);
CREATE INDEX idx_audit_trails_timestamp ON audit_trails(timestamp);

COMMENT ON TABLE audit_trails IS '审计日志表';
COMMENT ON COLUMN audit_trails.business_id IS '业务编号';
COMMENT ON COLUMN audit_trails.action IS '操作类型';
COMMENT ON COLUMN audit_trails.actor IS '操作人';
COMMENT ON COLUMN audit_trails.details IS '详细信息(JSON)';

-- ============================================
-- 6. 用户表（用于认证授权）
-- ============================================
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(128) NOT NULL UNIQUE,
    hashed_password VARCHAR(256) NOT NULL,
    full_name VARCHAR(128),
    role VARCHAR(32) NOT NULL DEFAULT 'contract_auditor',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

COMMENT ON TABLE users IS '用户表';
COMMENT ON COLUMN users.role IS '角色: contract_auditor/compliance_manager/system_admin';

-- ============================================
-- 7. 插入初始数据
-- ============================================

-- 插入测试用户（密码: admin123）
INSERT INTO users (username, email, hashed_password, full_name, role) VALUES
('admin', 'admin@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS8z8z8z8', '系统管理员', 'system_admin'),
('auditor', 'auditor@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS8z8z8z8', '合同审核员', 'contract_auditor'),
('manager', 'manager@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS8z8z8z8', '合规经理', 'compliance_manager')
ON CONFLICT (username) DO NOTHING;

-- ============================================
-- 8. 创建更新时间触发器
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_contract_documents_updated_at BEFORE UPDATE ON contract_documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_extracted_fields_updated_at BEFORE UPDATE ON extracted_fields
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- 完成
-- ============================================
\echo '数据库初始化完成！'

-- ============================================
-- 9. 规则引擎相关表
-- ============================================

-- 9.1 规则主表
\i init-rules.sql

-- 9.2 初始化规则数据
\i init-rules-data.sql

-- 创建规则表的更新时间触发器
CREATE TRIGGER update_rules_updated_at BEFORE UPDATE ON rules
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

\echo '规则引擎表初始化完成！'
