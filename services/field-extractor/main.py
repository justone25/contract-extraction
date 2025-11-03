"""
Field Extractor Service - 字段提取服务
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import sys
import os

# 添加 common 模块到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from common.logging_config import setup_logging
from common.config import settings
from mcp_tools import get_mcp_server

# 设置日志
setup_logging("field-extractor")

# 创建 FastAPI 应用
app = FastAPI(
    title="Field Extractor Service",
    description="字段提取服务",
    version="1.0.0"
)


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "field-extractor",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


# ============================================
# MCP 工具接口
# ============================================

@app.post("/mcp")
async def mcp_endpoint(request: dict):
    """
    MCP 工具接口
    
    接收 JSON-RPC 2.0 格式的请求，调用相应的 MCP 工具
    """
    import json
    
    try:
        # 获取 MCP 服务器
        mcp_server = get_mcp_server()
        
        # 处理请求
        request_str = json.dumps(request)
        response_str = await mcp_server.handle_request(request_str)
        
        # 返回响应
        return json.loads(response_str)
        
    except Exception as e:
        return {
            "jsonrpc": "2.0",
            "error": {
                "code": -32603,
                "message": "Internal error",
                "data": str(e)
            },
            "id": request.get("id")
        }


@app.get("/mcp/tools")
async def list_mcp_tools():
    """列出所有可用的 MCP 工具"""
    try:
        mcp_server = get_mcp_server()
        
        # 构造 listTools 请求
        request = {
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 1
        }
        
        import json
        request_str = json.dumps(request)
        response_str = await mcp_server.handle_request(request_str)
        response = json.loads(response_str)
        
        return response.get("result", {})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.FIELD_EXTRACTOR_PORT,
        log_level=settings.LOG_LEVEL.lower() if hasattr(settings, 'LOG_LEVEL') else "info"
    )
