"""
Contract Agent Service - 配置管理
"""
import os
from typing import Dict, Any
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # Agent 服务端口
    CONTRACT_AGENT_PORT: int = 8006
    
    # Contract Agent LLM 配置（从环境变量读取）
    CONTRACT_AGENT_LLM_API_URL: str = "https://api.deepseek.com/v1"
    CONTRACT_AGENT_LLM_API_KEY: str = ""
    CONTRACT_AGENT_LLM_MODEL: str = "deepseek-ai/DeepSeek-Chat"  # 默认使用 DeepSeek Chat
    CONTRACT_AGENT_LLM_MAX_TOKENS: int = 1500  # 优化性能：降低 max_tokens 以减少响应时间
    CONTRACT_AGENT_LLM_TEMPERATURE: float = 0.1  # LLM 温度参数，控制输出随机性 (0.0-1.0，值越小越一致)
    CONTRACT_AGENT_LLM_USE_OPENAI_PREFIX: bool = True  # DeepSeek 平台同样兼容 OpenAI 接口
    
    # MCP 服务端点配置
    DOCUMENT_INGESTOR_URL: str = "http://localhost:8001/mcp"
    FIELD_EXTRACTOR_URL: str = "http://localhost:8002/mcp"
    RULE_ENGINE_URL: str = "http://localhost:8082/api/rule-engine/mcp"
    REPORT_WRITER_URL: str = "http://localhost:8004/mcp"
    
    # 文档摄取服务 REST API 配置（用于文件上传）
    DOCUMENT_INGESTOR_REST_URL: str = "http://localhost:8001"
    
    # Mock Data Sources REST API 配置（用于业务编号验证和列表）
    MOCK_DATA_SOURCES_URL: str = "http://localhost:8083"
    
    # 请求超时配置
    REQUEST_TIMEOUT: int = 300
    
    class Config:
        env_file = [
            os.path.join(os.path.dirname(__file__), '../../config/development.env'),
            '.env'
        ]
        env_file_encoding = 'utf-8'
        case_sensitive = True
        extra = "ignore"  # 忽略未定义的字段，避免读取其他服务的配置时报错


# 全局配置实例
settings = Settings()


def get_mcp_services() -> Dict[str, Dict[str, Any]]:
    """获取 MCP 服务配置"""
    return {
        "document-ingestor": {
            "url": settings.DOCUMENT_INGESTOR_URL,
            "name": "文档摄取服务"
        },
        "field-extractor": {
            "url": settings.FIELD_EXTRACTOR_URL,
            "name": "字段提取服务"
        },
        "rule-engine": {
            "url": settings.RULE_ENGINE_URL,
            "name": "规则引擎服务"
        },
        "report-writer": {
            "url": settings.REPORT_WRITER_URL,
            "name": "报告生成服务"
        }
    }


# MCP 服务配置字典（延迟初始化）
MCP_SERVICES = get_mcp_services()
