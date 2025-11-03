"""
Document Ingestor MCP 工具
实现文档入库的 MCP 工具接口
"""
import sys
import os
import logging
from typing import Any, Dict, List
import base64
from io import BytesIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from common.mcp_base import MCPToolBase, ToolInputSchema, MCPServer, MCPError, MCPErrorCode
from common.database import get_db

from storage import MinIOStorage
from service import DocumentIngestorService
from fastapi import UploadFile

logger = logging.getLogger(__name__)


class DocumentIngestTool(MCPToolBase):
    """
    文档入库工具（已弃用）
    
    注意：此工具不再通过 MCP 协议暴露。文档上传应该由前端直接调用 REST API：
    POST /api/v1/upload
    
    保留此类的代码仅供参考，但不会被注册到 MCP 服务器中。
    """
    
    def __init__(self):
        super().__init__(
            name="document_ingest",
            description="上传并处理合同文档，执行 OCR 识别和版式解析。如果返回的 contract_type 为 'unknown'，系统不支持该文档类型，应拒绝服务。"
        )
        self.storage = MinIOStorage()
        self.service = DocumentIngestorService(self.storage)
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "business_id": {
                    "type": "string",
                    "description": "业务编号，用于关联多个合同文档"
                },
                "file_data": {
                    "type": "string",
                    "description": "文件内容（Base64 编码）"
                },
                "filename": {
                    "type": "string",
                    "description": "文件名（包含扩展名）"
                },
                "contract_type": {
                    "type": "string",
                    "description": "合同类型（可选），如 loan_contract, guarantee_contract 等",
                    "enum": [
                        "loan_contract",
                        "guarantee_contract",
                        "mortgage_contract",
                        "pledge_contract",
                        "financing_contract",
                        "loan_voucher",
                        "withdrawal_application",
                        "resolution",
                        "credit_approval",
                        "unknown"
                    ]
                },
                "upload_user": {
                    "type": "string",
                    "description": "上传用户（可选）"
                }
            },
            required=["business_id", "file_data", "filename"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行文档入库
        
        参数:
        - business_id: 业务编号
        - file_data: Base64 编码的文件内容
        - filename: 文件名
        - contract_type: 合同类型（可选）
        - upload_user: 上传用户（可选）
        
        返回:
        - 文档信息
        """
        try:
            # 提取参数
            business_id = arguments.get("business_id")
            file_data_b64 = arguments.get("file_data")
            filename = arguments.get("filename")
            contract_type = arguments.get("contract_type")
            upload_user = arguments.get("upload_user", "mcp_user")
            
            # 验证必需参数
            if not business_id:
                raise ValueError("Missing required parameter: business_id")
            if not file_data_b64:
                raise ValueError("Missing required parameter: file_data")
            if not filename:
                raise ValueError("Missing required parameter: filename")
            
            # 解码文件内容
            try:
                file_content = base64.b64decode(file_data_b64)
            except Exception as e:
                raise ValueError(f"Invalid base64 file_data: {str(e)}")
            
            # 创建 UploadFile 对象
            file = UploadFile(
                filename=filename,
                file=BytesIO(file_content)
            )
            
            # 获取数据库会话
            db = next(get_db())
            
            try:
                # 执行文档上传
                logger.info(f"Processing document ingest: business_id={business_id}, filename={filename}")
                
                result = await self.service.upload_document(
                    file=file,
                    business_id=business_id,
                    contract_type=contract_type,
                    upload_user=upload_user,
                    db=db
                )
                
                # 返回结果
                result_dict = {
                    "success": True,
                    "document_id": result.document_id,
                    "business_id": result.business_id,
                    "contract_type": result.contract_type,
                    "file_path": result.file_path,
                    "file_hash": result.file_hash,
                    "file_size": result.file_size,
                    "status": result.status,
                    "upload_time": result.upload_time.isoformat() if result.upload_time else None,
                    "message": "Document ingested successfully"
                }
                
                # 如果合同类型为 unknown，添加警告信息
                if result.contract_type == "unknown":
                    result_dict["warning"] = "文档类型识别失败，系统无法支持该文档类型。请确认文档类型是否正确。"
                    result_dict["supported_types"] = [
                        "loan_contract", "guarantee_contract", "mortgage_contract",
                        "pledge_contract", "financing_contract", "loan_voucher",
                        "withdrawal_application", "resolution", "credit_approval"
                    ]
                
                return result_dict
                
            finally:
                db.close()
                
        except ValueError as e:
            logger.error(f"Validation error: {str(e)}")
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Document ingest error: {str(e)}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to ingest document: {str(e)}"
            )


class DocumentQueryTool(MCPToolBase):
    """文档查询工具"""
    
    def __init__(self):
        super().__init__(
            name="document_query",
            description="查询文档信息，支持按文档 ID 或业务编号查询"
        )
        self.storage = MinIOStorage()
        self.service = DocumentIngestorService(self.storage)
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "document_id": {
                    "type": "string",
                    "description": "文档 ID（与 business_id 二选一）"
                },
                "business_id": {
                    "type": "string",
                    "description": "业务编号（与 document_id 二选一）"
                }
            },
            required=[]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行文档查询
        
        参数:
        - document_id: 文档 ID（可选）
        - business_id: 业务编号（可选）
        
        返回:
        - 文档信息
        """
        try:
            document_id = arguments.get("document_id")
            business_id = arguments.get("business_id")
            
            # 至少需要一个参数
            if not document_id and not business_id:
                raise ValueError("Either document_id or business_id is required")
            
            # 获取数据库会话
            db = next(get_db())
            
            try:
                if document_id:
                    # 按文档 ID 查询
                    logger.info(f"Querying document: document_id={document_id}")
                    document = await self.service.get_document(document_id, db)
                    
                    if not document:
                        return {
                            "success": False,
                            "message": f"Document not found: {document_id}"
                        }
                    
                    # 转换日期时间为字符串
                    doc_dict = document.dict()
                    if doc_dict.get('upload_time'):
                        doc_dict['upload_time'] = doc_dict['upload_time'].isoformat()
                    if doc_dict.get('created_at'):
                        doc_dict['created_at'] = doc_dict['created_at'].isoformat()
                    if doc_dict.get('updated_at'):
                        doc_dict['updated_at'] = doc_dict['updated_at'].isoformat()
                    
                    return {
                        "success": True,
                        "documents": [doc_dict]
                    }
                    
                else:
                    # 按业务编号查询
                    logger.info(f"Querying documents: business_id={business_id}")
                    documents = await self.service.get_documents_by_business(business_id, db)
                    
                    # 转换日期时间为字符串
                    docs_list = []
                    for doc in documents:
                        doc_dict = doc.dict()
                        if doc_dict.get('upload_time'):
                            doc_dict['upload_time'] = doc_dict['upload_time'].isoformat()
                        if doc_dict.get('created_at'):
                            doc_dict['created_at'] = doc_dict['created_at'].isoformat()
                        if doc_dict.get('updated_at'):
                            doc_dict['updated_at'] = doc_dict['updated_at'].isoformat()
                        docs_list.append(doc_dict)
                    
                    return {
                        "success": True,
                        "total": len(documents),
                        "documents": docs_list
                    }
                    
            finally:
                db.close()
                
        except ValueError as e:
            logger.error(f"Validation error: {str(e)}")
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Document query error: {str(e)}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to query document: {str(e)}"
            )


class DocumentStatusTool(MCPToolBase):
    """文档状态检查工具"""
    
    def __init__(self):
        super().__init__(
            name="document_status",
            description="检查文档处理状态和 OCR 结果"
        )
        self.storage = MinIOStorage()
        self.service = DocumentIngestorService(self.storage)
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "document_id": {
                    "type": "string",
                    "description": "文档 ID"
                }
            },
            required=["document_id"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行状态检查
        
        参数:
        - document_id: 文档 ID
        
        返回:
        - 文档状态信息
        """
        try:
            document_id = arguments.get("document_id")
            
            if not document_id:
                raise ValueError("Missing required parameter: document_id")
            
            # 获取数据库会话
            db = next(get_db())
            
            try:
                logger.info(f"Checking document status: document_id={document_id}")
                document = await self.service.get_document(document_id, db)
                
                if not document:
                    return {
                        "success": False,
                        "message": f"Document not found: {document_id}"
                    }
                
                return {
                    "success": True,
                    "document_id": document.id,
                    "status": document.status,
                    "ocr_confidence": float(document.ocr_confidence) if document.ocr_confidence else None,
                    "contract_type": document.contract_type,
                    "upload_time": document.upload_time.isoformat() if document.upload_time else None,
                    "processing_complete": document.status in ['completed', 'uploaded']
                }
                
            finally:
                db.close()
                
        except ValueError as e:
            logger.error(f"Validation error: {str(e)}")
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Status check error: {str(e)}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to check status: {str(e)}"
            )


def create_document_ingestor_mcp_server() -> MCPServer:
    """
    创建 Document Ingestor MCP 服务器
    
    注意：document_ingest 工具不在此注册，因为文档上传应该由前端直接调用 REST API，
    而不是通过 MCP 协议。Agent 只使用文档查询和状态检查工具。
    
    返回:
    - MCP 服务器实例
    """
    server = MCPServer()
    
    # 注册工具（只注册查询和状态检查工具，不注册上传工具）
    # DocumentIngestTool 已移除，因为文档上传应该通过 REST API 直接调用
    server.register_tool(DocumentQueryTool())
    server.register_tool(DocumentStatusTool())
    
    logger.info("Document Ingestor MCP server created with 2 tools (query and status)")
    
    return server


# 全局 MCP 服务器实例
_mcp_server: MCPServer = None


def get_mcp_server() -> MCPServer:
    """获取全局 MCP 服务器实例"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = create_document_ingestor_mcp_server()
    return _mcp_server
