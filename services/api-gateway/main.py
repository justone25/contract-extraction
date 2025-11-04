"""
API Gateway Service - 统一入口服务
"""
import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime
import httpx
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from config import settings, get_service_urls
from models import (
    ContractCheckRequest,
    ContractCheckResult,
    HealthResponse,
    ServiceHealth,
    RuleResult
)
from routes import router

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("Starting API Gateway Service...")
    logger.info(f"API Gateway will listen on port {settings.API_GATEWAY_PORT}")
    
    # 打印服务地址配置
    service_urls = get_service_urls()
    logger.info("Backend service URLs:")
    for name, url in service_urls.items():
        logger.info(f"  {name}: {url}")
    
    yield
    
    logger.info("Shutting down API Gateway Service...")


# 创建 FastAPI 应用
app = FastAPI(
    title="Contract Extraction API Gateway",
    description="合同提取系统统一入口服务",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "message": str(exc),
            "path": str(request.url)
        }
    )


# 根路径
@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "Contract Extraction API Gateway",
        "version": "1.0.0",
        "endpoints": {
            "contract_check": "/api/v1/contract-check",
            "health": "/health",
            "services_health": "/health/services",
            "docs": "/docs"
        }
    }


# 健康检查
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查端点"""
    return HealthResponse(
        status="healthy",
        service="api-gateway",
        version="1.0.0",
        timestamp=datetime.now()
    )


# 服务健康检查
@app.get("/health/services")
async def services_health_check():
    """检查所有后端服务的健康状态"""
    service_urls = get_service_urls()
    services_health = []
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in service_urls.items():
            health = ServiceHealth(
                name=name,
                url=url,
                status="unknown"
            )
            
            try:
                start_time = time.time()
                # 尝试访问健康检查端点
                health_endpoints = [
                    f"{url}/health",
                    f"{url}/api/health",
                    f"{url}/api/v1/health"
                ]
                
                response = None
                for endpoint in health_endpoints:
                    try:
                        response = await client.get(endpoint)
                        if response.status_code == 200:
                            break
                    except:
                        continue
                
                if response and response.status_code == 200:
                    health.status = "healthy"
                    health.response_time_ms = (time.time() - start_time) * 1000
                else:
                    health.status = "unhealthy"
                    health.error = f"Health check failed: {response.status_code if response else 'No response'}"
                    
            except Exception as e:
                health.status = "unhealthy"
                health.error = str(e)
            
            services_health.append(health)
    
    return {
        "status": "healthy" if all(s.status == "healthy" for s in services_health) else "degraded",
        "services": [s.dict() for s in services_health],
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.API_GATEWAY_PORT,
        reload=True
    )

