"""
API Gateway Service - 配置管理
"""
import os
from typing import Dict, Any
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # API Gateway 服务端口
    API_GATEWAY_PORT: int = 8000
    
    # 后端服务地址配置
    DOCUMENT_INGESTOR_URL: str = "http://localhost:8001"
    FIELD_EXTRACTOR_URL: str = "http://localhost:8002"
    RULE_ENGINE_URL: str = "http://localhost:8082"
    REPORT_WRITER_URL: str = "http://localhost:8004"
    CONTRACT_AGENT_URL: str = "http://localhost:8006"
    MOCK_DATA_SOURCES_URL: str = "http://localhost:8083"
    
    # 请求超时配置
    REQUEST_TIMEOUT: int = 300
    
    # CORS 配置
    CORS_ORIGINS: list = ["*"]  # 生产环境应限制具体域名
    
    class Config:
        env_file = [
            os.path.join(os.path.dirname(__file__), '../../config/development.env'),
            '.env'
        ]
        env_file_encoding = 'utf-8'
        case_sensitive = True
        extra = "ignore"


# 全局配置实例
settings = Settings()


def get_service_urls() -> Dict[str, str]:
    """获取服务地址配置"""
    return {
        "document-ingestor": settings.DOCUMENT_INGESTOR_URL,
        "field-extractor": settings.FIELD_EXTRACTOR_URL,
        "rule-engine": settings.RULE_ENGINE_URL,
        "report-writer": settings.REPORT_WRITER_URL,
        "contract-agent": settings.CONTRACT_AGENT_URL,
        "mock-data-sources": settings.MOCK_DATA_SOURCES_URL,
    }

