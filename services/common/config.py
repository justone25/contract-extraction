"""
共享配置
"""
import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""
    
    # 数据库配置
    DATABASE_URL: str = "postgresql://postgres:postgres123@localhost:5432/contract_db"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    REDIS_MAX_CONNECTIONS: int = 50
    
    # Milvus配置
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530
    MILVUS_COLLECTION: str = "contract_sections"
    
    # MinIO配置
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minio"
    MINIO_SECRET_KEY: str = "minio123"
    MINIO_BUCKET: str = "contracts"
    MINIO_SECURE: bool = False
    MINIO_PUBLIC_ENDPOINT: Optional[str] = None
    
    # Elasticsearch配置
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    
    # JWT配置
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    
    # DeepSeek OCR配置
    DEEPSEEK_OCR_URL: str = "https://api.siliconflow.cn/v1"
    DEEPSEEK_OCR_API_KEY: Optional[str] = None
    DEEPSEEK_OCR_MODEL: str = "deepseek-ai/DeepSeek-OCR"
    
    # Qwen3-32B配置（旧版，保持兼容性）
    QWEN_LLM_API_URL: str = "https://api.qwen.com/v1"
    QWEN_LLM_API_KEY: Optional[str] = None
    QWEN_LLM_MODEL: str = "qwen3-32b"
    QWEN_LLM_MAX_TOKENS: int = 30000
    
    # Field Extractor LLM配置（供字段提取服务使用，优先使用此配置）
    FIELD_EXTRACTOR_LLM_API_URL: Optional[str] = None
    FIELD_EXTRACTOR_LLM_API_KEY: Optional[str] = None
    FIELD_EXTRACTOR_LLM_MODEL: Optional[str] = None
    FIELD_EXTRACTOR_LLM_MAX_TOKENS: int = 30000
    
    # 服务端口
    DOCUMENT_INGESTOR_PORT: int = 8001
    FIELD_EXTRACTOR_PORT: int = 8002
    RULE_ENGINE_PORT: int = 8003
    REPORT_WRITER_PORT: int = 8004
    API_GATEWAY_PORT: int = 8000
    MOCKS_PORT: int = 8005
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # 性能配置
    MAX_WORKERS: int = 10
    REQUEST_TIMEOUT: int = 300
    
    class Config:
        # 支持多个配置文件，按优先级顺序读取
        env_file = [
            os.path.join(os.path.dirname(__file__), '../../config/development.env'),
            '.env'
        ]
        env_file_encoding = 'utf-8'
        case_sensitive = True
        extra = "ignore"  # 忽略配置文件中未定义的字段，避免验证错误


# 全局配置实例
settings = Settings()
