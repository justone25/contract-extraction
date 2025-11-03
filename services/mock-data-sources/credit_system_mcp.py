"""
信贷系统 MCP 工具接口
"""
import sys
import os
import logging
from typing import List, Dict, Any
import json

# 添加 common 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../common'))

from mcp_base import MCPToolBase, ToolInputSchema, MCPServer
from credit_system_mock import get_credit_system_service

logger = logging.getLogger(__name__)


class CreditQuotaTool(MCPToolBase):
    """获取贷款额度工具"""
    
    def __init__(self):
        super().__init__(
            name="get_loan_quota",
            description="获取贷款额度信息"
        )
        self.service = get_credit_system_service()
    
    def get_input_schema(self) -> ToolInputSchema:
        return ToolInputSchema(
            type="object",
            properties={
                "business_id": {
                    "type": "string",
                    "description": "业务编号"
                }
            },
            required=["business_id"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        business_id = arguments["business_id"]
        quota = self.service.get_quota(business_id)
        if quota:
            return quota.model_dump(mode='json')
        else:
            raise Exception(f"No quota found for business_id: {business_id}")


class CreditSystemMCPServer:
    """信贷系统 MCP 服务器"""
    
    def __init__(self):
        """初始化服务器"""
        self.server = MCPServer()
        self.service = get_credit_system_service()
        self._register_tools()
        logger.info("Initialized CreditSystemMCPServer")
    
    def _register_tools(self):
        """注册所有工具"""
        self.server.register_tool(CreditQuotaTool())
        # 可以添加更多工具
        logger.info("Registered credit system tools")
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """返回可用的工具列表"""
        return [
            {
                "name": "get_loan_quota",
                "description": "获取贷款额度信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "business_id": {
                            "type": "string",
                            "description": "业务编号"
                        }
                    },
                    "required": ["business_id"]
                }
            },
            {
                "name": "get_repayment_plans",
                "description": "获取还款计划",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "business_id": {
                            "type": "string",
                            "description": "业务编号"
                        }
                    },
                    "required": ["business_id"]
                }
            },
            {
                "name": "get_contract_registration",
                "description": "获取合同登记信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "business_id": {
                            "type": "string",
                            "description": "业务编号"
                        }
                    },
                    "required": ["business_id"]
                }
            },
            {
                "name": "get_pricing_info",
                "description": "获取定价信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "business_id": {
                            "type": "string",
                            "description": "业务编号"
                        }
                    },
                    "required": ["business_id"]
                }
            },
            {
                "name": "get_all_credit_data",
                "description": "获取完整的信贷系统数据（包括额度、还款计划、合同登记、定价）",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "business_id": {
                            "type": "string",
                            "description": "业务编号"
                        }
                    },
                    "required": ["business_id"]
                }
            }
        ]
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """调用指定的工具"""
        try:
            logger.info(f"Calling tool: {tool_name}")
            
            # 验证参数
            if not self.validate_arguments(tool_name, arguments):
                return MCPToolResult(
                    success=False,
                    error_message=f"Invalid arguments for tool '{tool_name}'"
                )
            
            # 根据工具名称调用相应的方法
            if tool_name == "get_loan_quota":
                return await self._get_loan_quota(arguments)
            elif tool_name == "get_repayment_plans":
                return await self._get_repayment_plans(arguments)
            elif tool_name == "get_contract_registration":
                return await self._get_contract_registration(arguments)
            elif tool_name == "get_pricing_info":
                return await self._get_pricing_info(arguments)
            elif tool_name == "get_all_credit_data":
                return await self._get_all_credit_data(arguments)
            else:
                return MCPToolResult(
                    success=False,
                    error_message=f"Unknown tool: {tool_name}"
                )
        except Exception as e:
            return self.handle_error(e, tool_name, arguments)
    
    async def _get_loan_quota(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """获取贷款额度信息"""
        business_id = arguments["business_id"]
        quota = self.service.get_quota(business_id)
        
        if quota:
            return MCPToolResult(
                success=True,
                data=quota.model_dump(mode='json'),
                metadata={"business_id": business_id}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No quota found for business_id: {business_id}"
            )
    
    async def _get_repayment_plans(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """获取还款计划"""
        business_id = arguments["business_id"]
        plans = self.service.get_repayment_plans(business_id)
        
        if plans:
            return MCPToolResult(
                success=True,
                data={
                    "business_id": business_id,
                    "total_periods": len(plans),
                    "repayment_plans": [plan.model_dump(mode='json') for plan in plans]
                },
                metadata={"business_id": business_id, "plan_count": len(plans)}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No repayment plans found for business_id: {business_id}"
            )
    
    async def _get_contract_registration(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """获取合同登记信息"""
        business_id = arguments["business_id"]
        registration = self.service.get_contract_registration(business_id)
        
        if registration:
            return MCPToolResult(
                success=True,
                data=registration.model_dump(mode='json'),
                metadata={"business_id": business_id}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No contract registration found for business_id: {business_id}"
            )
    
    async def _get_pricing_info(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """获取定价信息"""
        business_id = arguments["business_id"]
        pricing = self.service.get_pricing(business_id)
        
        if pricing:
            return MCPToolResult(
                success=True,
                data=pricing.model_dump(mode='json'),
                metadata={"business_id": business_id}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No pricing info found for business_id: {business_id}"
            )
    
    async def _get_all_credit_data(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """获取完整的信贷系统数据"""
        business_id = arguments["business_id"]
        data = self.service.get_all_data(business_id)
        
        if data:
            return MCPToolResult(
                success=True,
                data={
                    "business_id": business_id,
                    "quota": data.quota.model_dump(mode='json'),
                    "repayment_plans": [plan.model_dump(mode='json') for plan in data.repayment_plans],
                    "contract_registration": data.contract_registration.model_dump(mode='json'),
                    "pricing": data.pricing.model_dump(mode='json')
                },
                metadata={"business_id": business_id}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No data found for business_id: {business_id}"
            )
    
    def validate_arguments(self, tool_name: str, arguments: Dict[str, Any]) -> bool:
        """验证工具参数"""
        try:
            # 所有工具都需要 business_id
            return "business_id" in arguments and isinstance(arguments["business_id"], str)
        except Exception as e:
            logger.error(f"Error validating arguments: {e}")
            return False


# 全局工具实例
_mcp_tools = None


def get_mcp_tools() -> CreditSystemMCPTools:
    """获取全局 MCP 工具实例"""
    global _mcp_tools
    if _mcp_tools is None:
        _mcp_tools = CreditSystemMCPTools()
    return _mcp_tools
