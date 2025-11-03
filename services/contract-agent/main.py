"""
Contract Agent Service - FastAPI 主应用
"""
import logging
import sys
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(__file__))

from config import settings
from api.routes import router

# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.REQUEST_TIMEOUT if hasattr(settings, 'LOG_LEVEL') else 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    from config import MCP_SERVICES
    from utils.performance_monitor import start_performance_monitoring
    from utils.agent_cache import agent_cache_manager
    from utils.http_client import http_client_manager
    from utils.session_manager import session_manager

    logger.info("Contract Agent Service starting up...")
    logger.info(f"Agent will discover tools from {len(MCP_SERVICES)} services")

    # 启动性能监控
    start_performance_monitoring()
    logger.info("Performance monitoring started")

    # 启动 Agent 缓存管理器
    await agent_cache_manager.start()
    logger.info("Agent cache manager started")

    # 启动会话管理器
    await session_manager.start()
    logger.info("Session manager started")

    # 预加载 Agent（可选，可以延迟到第一次请求时加载）
    # from agent import get_agent
    # await get_agent()
    # logger.info("Agent preloaded")

    yield

    # 关闭时执行
    logger.info("Contract Agent Service shutting down...")

    # 关闭各种管理器
    await session_manager.shutdown()
    await http_client_manager.close()
    await agent_cache_manager.shutdown()
    from utils.performance_monitor import stop_performance_monitoring
    await stop_performance_monitoring()


# 创建 FastAPI 应用
app = FastAPI(
    title="Contract Agent Service",
    description="合同校验 Agent 服务，基于 CrewAI 和 MCP 协议",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)
from api import test_routes, streaming_routes
app.include_router(test_routes.test_router)
app.include_router(streaming_routes.router)

# 添加根路径的健康检查端点（用于健康检查脚本）
@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": "contract-agent",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.CONTRACT_AGENT_PORT,
        log_level="info"
    )

