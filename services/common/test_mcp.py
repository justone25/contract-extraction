"""
MCP 框架测试
"""
import asyncio
import json
from mcp_base import MCPServer, MCPToolBase, ToolInputSchema


class EchoTool(MCPToolBase):
    """测试工具：回显输入"""
    
    def __init__(self):
        super().__init__(
            name="echo",
            description="回显输入的消息"
        )
    
    def get_input_schema(self) -> ToolInputSchema:
        return ToolInputSchema(
            type="object",
            properties={
                "message": {
                    "type": "string",
                    "description": "要回显的消息"
                }
            },
            required=["message"]
        )
    
    async def execute(self, arguments: dict) -> dict:
        message = arguments.get("message", "")
        return {
            "echo": message,
            "length": len(message)
        }


async def test_mcp_server():
    """测试MCP服务器"""
    # 创建服务器
    server = MCPServer()
    
    # 注册工具
    echo_tool = EchoTool()
    server.register_tool(echo_tool)
    
    # 测试 listTools
    print("测试 listTools:")
    list_request = json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/list",
        "id": 1
    })
    response = await server.handle_request(list_request)
    print(f"响应: {response}\n")
    
    # 测试 callTool
    print("测试 callTool:")
    call_request = json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "echo",
            "arguments": {
                "message": "Hello, MCP!"
            }
        },
        "id": 2
    })
    response = await server.handle_request(call_request)
    print(f"响应: {response}\n")
    
    # 测试错误处理
    print("测试错误处理（工具不存在）:")
    error_request = json.dumps({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "nonexistent",
            "arguments": {}
        },
        "id": 3
    })
    response = await server.handle_request(error_request)
    print(f"响应: {response}\n")


if __name__ == "__main__":
    print("========================================")
    print("MCP 框架测试")
    print("========================================\n")
    asyncio.run(test_mcp_server())
    print("========================================")
    print("测试完成")
    print("========================================")
