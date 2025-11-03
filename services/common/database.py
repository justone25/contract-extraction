"""
数据库连接和模型定义
"""
from sqlalchemy import create_engine, Column, String, Integer, BigInteger, DECIMAL, Boolean, TIMESTAMP, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime
import os

# 数据库URL
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres123@localhost:5432/contract_db")

# 创建引擎
engine = create_engine(
    DATABASE_URL,
    pool_size=int(os.getenv("DATABASE_POOL_SIZE", "10")),
    max_overflow=int(os.getenv("DATABASE_MAX_OVERFLOW", "20")),
    pool_pre_ping=True,
    echo=False
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 基类
Base = declarative_base()


# ============================================
# 数据库模型
# ============================================

class ContractDocument(Base):
    """合同文档模型"""
    __tablename__ = "contract_documents"
    
    id = Column(String(64), primary_key=True)
    business_id = Column(String(64), nullable=False, index=True)
    contract_type = Column(String(50), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_hash = Column(String(64))
    ocr_confidence = Column(DECIMAL(3, 2))
    content_text = Column(Text, nullable=True)  # 存储解析后的Markdown文本（非图片文档和图片OCR结果）
    upload_time = Column(TIMESTAMP, default=datetime.utcnow)
    upload_user = Column(String(64))
    status = Column(String(20), default='processing', index=True)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    extracted_fields = relationship("ExtractedField", back_populates="document", cascade="all, delete-orphan")


class ExtractedField(Base):
    """提取字段模型"""
    __tablename__ = "extracted_fields"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    document_id = Column(String(64), ForeignKey('contract_documents.id', ondelete='CASCADE'), nullable=False, index=True)
    field_name = Column(String(100), nullable=False, index=True)
    raw_text = Column(Text)
    standardized_value = Column(JSONB)
    confidence = Column(DECIMAL(3, 2))
    source_location = Column(JSONB)
    needs_confirmation = Column(Boolean, default=False, index=True)
    confirmed_by = Column(String(64))
    confirmed_at = Column(TIMESTAMP)
    extraction_method = Column(String(20))
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    document = relationship("ContractDocument", back_populates="extracted_fields")


class RuleExecutionResult(Base):
    """规则执行结果模型"""
    __tablename__ = "rule_execution_results"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    business_id = Column(String(64), nullable=False, index=True)
    rule_id = Column(String(20), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)
    severity = Column(String(20), index=True)
    evidence = Column(JSONB)
    message = Column(Text)
    remedy = Column(Text)
    execution_time = Column(TIMESTAMP, default=datetime.utcnow)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)


class CheckReport(Base):
    """校验报告模型"""
    __tablename__ = "check_reports"
    
    id = Column(String(64), primary_key=True)
    business_id = Column(String(64), nullable=False, unique=True, index=True)
    total_rules = Column(Integer)
    passed_rules = Column(Integer)
    warning_rules = Column(Integer)
    error_rules = Column(Integer)
    confirmation_status = Column(String(30), default='pending_manual_review', index=True)
    report_json_url = Column(String(512))
    report_pdf_url = Column(String(512))
    created_at = Column(TIMESTAMP, default=datetime.utcnow, index=True)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditTrail(Base):
    """审计日志模型"""
    __tablename__ = "audit_trails"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    business_id = Column(String(64), nullable=False, index=True)
    action = Column(String(50), nullable=False, index=True)
    actor = Column(String(64))
    details = Column(JSONB)
    timestamp = Column(TIMESTAMP, default=datetime.utcnow, index=True)


class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(64), nullable=False, unique=True, index=True)
    email = Column(String(128), nullable=False, unique=True, index=True)
    hashed_password = Column(String(256), nullable=False)
    full_name = Column(String(128))
    role = Column(String(32), nullable=False, default='contract_auditor', index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================
# 数据库会话管理
# ============================================

def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库（创建所有表）"""
    Base.metadata.create_all(bind=engine)
