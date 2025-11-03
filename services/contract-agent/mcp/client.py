"""
MCP 协议客户端
实现 JSON-RPC 2.0 over HTTP POST
"""
import json
import logging
import httpx
from typing import Any, Dict, Optional
from utils.http_client import http_handler

logger = logging.getLogger(__name__)


class MCPClient:
    """MCP 协议客户端"""

    def __init__(self, timeout: int = 300):
        self.timeout = timeout
    
    async def close(self):
        """关闭客户端（用于兼容性，实际不需要关闭连接）"""
        # MCPClient 使用全局的 http_handler，不需要单独关闭
        pass
    
    async def call_tool(
        self,
        service_url: str,
        tool_name: str,
        arguments: Dict[str, Any],
        request_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        调用 MCP 工具
        
        Args:
            service_url: MCP 服务 URL
            tool_name: 工具名称
            arguments: 工具参数
            request_id: 请求 ID（可选）
        
        Returns:
            工具执行结果
        """
        if request_id is None:
            import time
            request_id = int(time.time() * 1000)
        
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            },
            "id": request_id
        }
        
        try:
            logger.debug(f"Calling MCP tool: {tool_name} at {service_url}")
            response = await http_handler.post_json(
                service_url,
                data=request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 检查 MCP 错误响应（error 字段可能为 null）
            if "error" in result and result["error"] is not None:
                error = result["error"]
                if isinstance(error, dict):
                    raise MCPError(
                        code=error.get("code", -1),
                        message=error.get("message", "Unknown error"),
                        data=error.get("data")
                    )
                else:
                    raise MCPError(
                        code=-1,
                        message=f"Error: {error}"
                    )
            
            # 返回结果内容
            if "result" in result:
                result_content = result["result"]
                # MCP 工具调用结果通常在 result.content 中
                if isinstance(result_content, dict) and "content" in result_content:
                    return result_content["content"]
                return result_content
            
            return result
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP error calling MCP tool {tool_name}: {e}")
            raise MCPError(code=-32603, message=f"HTTP error: {str(e)}")
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            raise MCPError(code=-32700, message=f"Parse error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error calling MCP tool {tool_name}: {e}")
            raise MCPError(code=-32603, message=f"Internal error: {str(e)}")
    
    async def list_tools(self, service_url: str) -> list:
        """
        获取服务提供的工具列表
        
        Args:
            service_url: MCP 服务 URL
        
        Returns:
            工具列表
        """
        request = {
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 1
        }
        
        try:
            logger.debug(f"Listing tools from {service_url}")
            response = await http_handler.post_json(
                service_url,
                data=request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 检查错误（error 字段可能为 null）
            if "error" in result and result["error"] is not None:
                error = result["error"]
                if isinstance(error, dict):
                    raise MCPError(
                        code=error.get("code", -1),
                        message=error.get("message", "Unknown error")
                    )
                else:
                    raise MCPError(
                        code=-1,
                        message=f"Error: {error}"
                    )
            
            # 返回工具列表
            if "result" in result:
                tools_result = result["result"]
                if isinstance(tools_result, dict):
                    if "tools" in tools_result:
                        return tools_result["tools"]
                    # 有些服务可能直接返回工具列表作为 result
                    elif isinstance(tools_result.get("tools"), list):
                        return tools_result["tools"]
                elif isinstance(tools_result, list):
                    return tools_result
                return []
            
            return []
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP error listing tools from {service_url}: {e}")
            raise MCPError(code=-32603, message=f"HTTP error: {str(e)}")
        except Exception as e:
            logger.error(f"Error listing tools from {service_url}: {e}")
            raise MCPError(code=-32603, message=f"Error: {str(e)}")
    
    async def initialize(self, service_url: str) -> Dict[str, Any]:
        """
        初始化 MCP 连接
        
        Args:
            service_url: MCP 服务 URL
        
        Returns:
            初始化结果
        """
        request = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "contract-agent",
                    "version": "1.0.0"
                }
            },
            "id": 1
        }
        
        try:
            response = await http_handler.post_json(
                service_url,
                data=request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"Initialize failed for {service_url}: {e}")
            # 初始化失败不影响工具发现，返回空结果
            return {}


class MCPError(Exception):
    """MCP 错误"""
    
    def __init__(self, code: int, message: str, data: Any = None):
        self.code = code
        self.message = message
        self.data = data
        super().__init__(f"MCP Error {code}: {message}")

