"""
API 模型定义
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime


class FileInfo(BaseModel):
    """文件信息"""
    name: str
    content: str = ""  # Base64 编码（已废弃，文件现在直接上传到 document-ingestor）
    size: Optional[int] = None
    type: Optional[str] = None
    documentId: Optional[str] = None  # 文档ID（文件已上传时）
    documentInfo: Optional[Dict[str, Any]] = None  # 文档信息（文件已上传时）


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str
    files: Optional[List[FileInfo]] = None
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    """聊天响应"""
    conversation_id: str
    message_id: str
    sse_url: str


class ThinkingStep(BaseModel):
    """思考步骤"""
    step: str
    timestamp: Optional[float] = None


class ToolCallInfo(BaseModel):
    """工具调用信息"""
    tool_name: str
    input: Dict[str, Any]
    output: Optional[Any] = None
    status: str  # started, completed, error
    error: Optional[str] = None
    timestamp: Optional[float] = None


class SSEMessage(BaseModel):
    """SSE 消息"""
    type: str  # text, thinking, tool_call_start, tool_call_result, tool_call_end, message_complete, error
    content: Optional[str] = None
    tool_name: Optional[str] = None
    tool_result: Optional[Dict[str, Any]] = None
    tool_input: Optional[Dict[str, Any]] = None
    thinking_step: Optional[str] = None  # 单个思考步骤
    thinking_steps: Optional[List[str]] = None  # 所有思考步骤
    tool_calls: Optional[List[Dict[str, Any]]] = None  # 所有工具调用
    message_id: str
    conversation_id: Optional[str] = None
    error: Optional[str] = None

