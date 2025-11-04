"""
API Gateway Service - 数据模型
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class ContractCheckRequest(BaseModel):
    """批量合同校验请求"""
    business_id: str = Field(..., description="业务编号", example="BIZ20240101001")
    document_ids: Optional[List[str]] = Field(None, description="文档ID列表（可选，不提供则查询该业务的所有文档）")
    rule_set: Optional[List[str]] = Field(None, description="规则集合（可选，如 ['R1', 'R2', 'R3'] 或 ['R1-R5']，不提供则执行所有规则）")
    trigger_user: Optional[str] = Field(None, description="触发人信息")
    auto_extract_fields: bool = Field(True, description="是否自动提取字段（默认 true）")
    save_to_db: bool = Field(True, description="是否保存结果到数据库（默认 true）")


class RuleResult(BaseModel):
    """规则执行结果"""
    rule_id: str
    rule_name: str
    passed: bool
    status: str  # pass, warn, error
    message: Optional[str] = None
    error_message: Optional[str] = None
    remedy_suggestion: Optional[str] = None
    evidence: Optional[Dict[str, Any]] = None
    execution_time: Optional[float] = None


class ContractCheckResult(BaseModel):
    """合同校验结果"""
    business_id: str
    batch_id: str
    status: str  # completed, failed, processing
    total_rules: int
    passed_rules: int
    warning_rules: int
    error_rules: int
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: Optional[float] = None
    results: List[RuleResult] = []
    extracted_fields: Optional[Dict[str, Any]] = None
    confirmation_status: str = "pending_manual_review"  # pending_manual_review, approved_for_writeback, rejected
    error: Optional[str] = None


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    service: str
    version: str
    timestamp: datetime
    services: Dict[str, Any] = {}


class ServiceHealth(BaseModel):
    """服务健康状态"""
    name: str
    url: str
    status: str  # healthy, unhealthy, unknown
    response_time_ms: Optional[float] = None
    error: Optional[str] = None

