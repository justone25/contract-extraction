"""
MCP (Model Context Protocol) 基础框架
实现 JSON-RPC 2.0 协议和 MCP 工具接口
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)


class MCPErrorCode(Enum):
    """MCP 错误码"""
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603


class MCPError(Exception):
    """MCP 错误"""
    def __init__(self, code: MCPErrorCode, message: str, data: Optional[Any] = None):
        self.code = code.value
        self.message = message
        self.data = data
        super().__init__(message)


class ToolInputSchema(BaseModel):
    """工具输入 Schema"""
    type: str = "object"
    properties: Dict[str, Any]
    required: List[str] = Field(default_factory=list)


class ToolDefinition(BaseModel):
    """工具定义"""
    name: str
    description: str
    inputSchema: ToolInputSchema


class MCPRequest(BaseModel):
    """MCP 请求"""
    jsonrpc: str = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[int | str] = None


class MCPResponse(BaseModel):
    """MCP 响应"""
    jsonrpc: str = "2.0"
    id: Optional[int | str] = None
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None


class MCPToolBase(ABC):
    """MCP 工具基类"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        pass
    
    @abstractmethod
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """执行工具"""
        pass
    
    def get_definition(self) -> ToolDefinition:
        """获取工具定义"""
        return ToolDefinition(
            name=self.name,
            description=self.description,
            inputSchema=self.get_input_schema()
        )


class MCPServer:
    """MCP 服务器"""
    
    def __init__(self):
        self.tools: Dict[str, MCPToolBase] = {}
    
    def register_tool(self, tool: MCPToolBase):
        """注册工具"""
        self.tools[tool.name] = tool
        logger.info(f"Registered MCP tool: {tool.name}")
    
    async def handle_request(self, request_data: str) -> str:
        """处理请求"""
        try:
            # 解析请求
            try:
                request_dict = json.loads(request_data)
                request = MCPRequest(**request_dict)
            except json.JSONDecodeError:
                raise MCPError(
                    MCPErrorCode.PARSE_ERROR,
                    "Invalid JSON"
                )
            except Exception as e:
                raise MCPError(
                    MCPErrorCode.INVALID_REQUEST,
                    f"Invalid request: {str(e)}"
                )
            
            # 处理方法
            if request.method == "tools/list":
                result = await self._handle_list_tools()
            elif request.method == "tools/call":
                result = await self._handle_call_tool(request.params or {})
            else:
                raise MCPError(
                    MCPErrorCode.METHOD_NOT_FOUND,
                    f"Method not found: {request.method}"
                )
            
            # 返回成功响应
            response = MCPResponse(
                id=request.id,
                result=result
            )
            return response.model_dump_json()
            
        except MCPError as e:
            # 返回错误响应
            response = MCPResponse(
                id=request.id if 'request' in locals() else None,
                error={
                    "code": e.code,
                    "message": e.message,
                    "data": e.data
                }
            )
            return response.model_dump_json()
        except Exception as e:
            # 返回内部错误
            logger.error(f"Internal error: {str(e)}", exc_info=True)
            response = MCPResponse(
                id=request.id if 'request' in locals() else None,
                error={
                    "code": MCPErrorCode.INTERNAL_ERROR.value,
                    "message": "Internal error",
                    "data": str(e)
                }
            )
            return response.model_dump_json()
    
    async def _handle_list_tools(self) -> Dict[str, Any]:
        """处理 listTools 请求"""
        tools = [tool.get_definition().model_dump() for tool in self.tools.values()]
        return {"tools": tools}
    
    async def _handle_call_tool(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """处理 callTool 请求"""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if not tool_name:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                "Missing tool name"
            )
        
        tool = self.tools.get(tool_name)
        if not tool:
            raise MCPError(
                MCPErrorCode.METHOD_NOT_FOUND,
                f"Tool not found: {tool_name}"
            )
        
        try:
            result = await tool.execute(arguments)
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result, ensure_ascii=False)
                    }
                ]
            }
        except Exception as e:
            logger.error(f"Tool execution error: {str(e)}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Tool execution failed: {str(e)}"
            )


# 工具注册装饰器
def mcp_tool(name: str, description: str):
    """MCP 工具装饰器"""
    def decorator(cls):
        cls._mcp_name = name
        cls._mcp_description = description
        return cls
    return decorator
