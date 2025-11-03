"""
Document Ingestor Service - 文档入库与OCR处理服务
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import sys
import os

# 添加 common 模块到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from common.logging_config import setup_logging
from common.config import settings
from common.database import get_db
from sqlalchemy.orm import Session

from storage import MinIOStorage
from models import DocumentUploadRequest, DocumentUploadResponse
from service import DocumentIngestorService
from mcp_tools import get_mcp_server

# 设置日志
setup_logging("document-ingestor")

# 创建 FastAPI 应用
app = FastAPI(
    title="Document Ingestor Service",
    description="文档入库与OCR处理服务",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],  # 包括 OPTIONS 方法
    allow_headers=["*"],
)

# 初始化存储
storage = MinIOStorage()

# 初始化服务
document_service = DocumentIngestorService(storage)


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "document-ingestor",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/v1/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    business_id: Optional[str] = Form(None),  # 改为可选，允许为空
    contract_type: Optional[str] = Form(None),
    upload_user: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    上传合同文档
    
    参数:
    - file: 文件（PDF、Word、图片）
    - business_id: 业务编号（可选，如果未提供则留空，Agent会在后续对话中要求用户提供）
    - contract_type: 合同类型（可选，系统会自动识别）
    - upload_user: 上传用户
    """
    try:
        # 如果business_id为空字符串或None，转换为None
        business_id = business_id.strip() if business_id else None
        if business_id == '':
            business_id = None
        
        result = await document_service.upload_document(
            file=file,
            business_id=business_id or '',  # 传递空字符串给service层处理
            contract_type=contract_type,
            upload_user=upload_user,
            db=db
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/upload-batch")
async def upload_documents_batch(
    files: List[UploadFile] = File(...),
    business_id: str = Form(...),
    upload_user: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    批量上传合同文档
    
    参数:
    - files: 文件列表
    - business_id: 业务编号
    - upload_user: 上传用户
    """
    try:
        results = []
        for file in files:
            result = await document_service.upload_document(
                file=file,
                business_id=business_id,
                contract_type=None,
                upload_user=upload_user,
                db=db
            )
            results.append(result)
        
        return {
            "business_id": business_id,
            "total_files": len(files),
            "uploaded": len(results),
            "documents": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/document/{document_id}")
async def get_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    """获取文档信息"""
    try:
        document = await document_service.get_document(document_id, db)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        return document
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/documents/business/{business_id}")
async def get_documents_by_business(
    business_id: str,
    db: Session = Depends(get_db)
):
    """根据业务编号获取所有文档"""
    try:
        documents = await document_service.get_documents_by_business(business_id, db)
        return {
            "business_id": business_id,
            "total": len(documents),
            "documents": documents
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# 文件访问接口
# ============================================

@app.get("/api/v1/document/{document_id}/download")
async def get_document_download(
    document_id: str,
    db: Session = Depends(get_db)
):
    """
    获取文档的预签名下载地址
    """
    document = await document_service.get_document(document_id, db)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # document.file_path 形如 "contracts/...."
    object_name = document.file_path
    if object_name.startswith(f"{storage.bucket_name}/"):
        object_name = object_name[len(storage.bucket_name) + 1 :]
    
    try:
        presigned_url = storage.get_file_url(object_name)
        return {
            "document_id": document_id,
            "file_url": presigned_url,
            "expires_in": 3600
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
        port=settings.DOCUMENT_INGESTOR_PORT,
        log_level=settings.LOG_LEVEL.lower()
    )
