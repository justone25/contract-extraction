"""
模拟服务 MCP 工具接口（企业信息 + 身份核查）
"""
import sys
import os
import logging
from typing import List, Dict, Any

# 添加 common 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../common'))

from mcp_base import MCPToolBase, MCPToolResult
from enterprise_info_mock import get_enterprise_info_service
from identity_check_mock import get_identity_check_service

logger = logging.getLogger(__name__)


class EnterpriseInfoMCPTools(MCPToolBase):
    """企业信息 MCP 工具集"""
    
    def __init__(self):
        """初始化工具集"""
        super().__init__()
        self.service = get_enterprise_info_service()
        logger.info("Initialized EnterpriseInfoMCPTools")
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """返回可用的工具列表"""
        return [
            {
                "name": "get_enterprise_by_name",
                "description": "根据企业名称查询企业信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "enterprise_name": {
                            "type": "string",
                            "description": "企业名称"
                        }
                    },
                    "required": ["enterprise_name"]
                }
            },
            {
                "name": "get_enterprise_by_code",
                "description": "根据统一社会信用代码查询企业信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "credit_code": {
                            "type": "string",
                            "description": "统一社会信用代码"
                        }
                    },
                    "required": ["credit_code"]
                }
            },
            {
                "name": "verify_legal_representative",
                "description": "验证企业法定代表人",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "enterprise_name": {
                            "type": "string",
                            "description": "企业名称"
                        },
                        "legal_representative": {
                            "type": "string",
                            "description": "法定代表人姓名"
                        }
                    },
                    "required": ["enterprise_name", "legal_representative"]
                }
            },
            {
                "name": "verify_credit_code",
                "description": "验证企业统一社会信用代码",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "enterprise_name": {
                            "type": "string",
                            "description": "企业名称"
                        },
                        "credit_code": {
                            "type": "string",
                            "description": "统一社会信用代码"
                        }
                    },
                    "required": ["enterprise_name", "credit_code"]
                }
            },
            {
                "name": "verify_official_seal",
                "description": "验证企业公章名称",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "enterprise_name": {
                            "type": "string",
                            "description": "企业名称"
                        },
                        "seal_name": {
                            "type": "string",
                            "description": "公章名称"
                        }
                    },
                    "required": ["enterprise_name", "seal_name"]
                }
            }
        ]
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """调用指定的工具"""
        try:
            logger.info(f"Calling tool: {tool_name}")
            
            if not self.validate_arguments(tool_name, arguments):
                return MCPToolResult(
                    success=False,
                    error_message=f"Invalid arguments for tool '{tool_name}'"
                )
            
            if tool_name == "get_enterprise_by_name":
                return await self._get_enterprise_by_name(arguments)
            elif tool_name == "get_enterprise_by_code":
                return await self._get_enterprise_by_code(arguments)
            elif tool_name == "verify_legal_representative":
                return await self._verify_legal_representative(arguments)
            elif tool_name == "verify_credit_code":
                return await self._verify_credit_code(arguments)
            elif tool_name == "verify_official_seal":
                return await self._verify_official_seal(arguments)
            else:
                return MCPToolResult(
                    success=False,
                    error_message=f"Unknown tool: {tool_name}"
                )
        except Exception as e:
            return self.handle_error(e, tool_name, arguments)
    
    async def _get_enterprise_by_name(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """根据企业名称查询"""
        enterprise_name = arguments["enterprise_name"]
        info = self.service.get_by_name(enterprise_name)
        
        if info:
            return MCPToolResult(
                success=True,
                data={
                    "basic_info": info.basic_info.model_dump(mode='json'),
                    "shareholders": [s.model_dump(mode='json') for s in info.shareholders]
                },
                metadata={"enterprise_name": enterprise_name}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No enterprise found with name: {enterprise_name}"
            )
    
    async def _get_enterprise_by_code(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """根据信用代码查询"""
        credit_code = arguments["credit_code"]
        info = self.service.get_by_credit_code(credit_code)
        
        if info:
            return MCPToolResult(
                success=True,
                data={
                    "basic_info": info.basic_info.model_dump(mode='json'),
                    "shareholders": [s.model_dump(mode='json') for s in info.shareholders]
                },
                metadata={"credit_code": credit_code}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No enterprise found with credit_code: {credit_code}"
            )
    
    async def _verify_legal_representative(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """验证法定代表人"""
        enterprise_name = arguments["enterprise_name"]
        legal_rep = arguments["legal_representative"]
        is_valid = self.service.verify_legal_representative(enterprise_name, legal_rep)
        
        return MCPToolResult(
            success=True,
            data={
                "enterprise_name": enterprise_name,
                "legal_representative": legal_rep,
                "is_valid": is_valid,
                "message": "验证通过" if is_valid else "法定代表人不匹配"
            },
            metadata={"enterprise_name": enterprise_name, "is_valid": is_valid}
        )
    
    async def _verify_credit_code(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """验证信用代码"""
        enterprise_name = arguments["enterprise_name"]
        credit_code = arguments["credit_code"]
        is_valid = self.service.verify_credit_code(enterprise_name, credit_code)
        
        return MCPToolResult(
            success=True,
            data={
                "enterprise_name": enterprise_name,
                "credit_code": credit_code,
                "is_valid": is_valid,
                "message": "验证通过" if is_valid else "统一社会信用代码不匹配"
            },
            metadata={"enterprise_name": enterprise_name, "is_valid": is_valid}
        )
    
    async def _verify_official_seal(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """验证公章"""
        enterprise_name = arguments["enterprise_name"]
        seal_name = arguments["seal_name"]
        is_valid = self.service.verify_official_seal(enterprise_name, seal_name)
        
        return MCPToolResult(
            success=True,
            data={
                "enterprise_name": enterprise_name,
                "seal_name": seal_name,
                "is_valid": is_valid,
                "message": "验证通过" if is_valid else "公章名称不匹配"
            },
            metadata={"enterprise_name": enterprise_name, "is_valid": is_valid}
        )
    
    def validate_arguments(self, tool_name: str, arguments: Dict[str, Any]) -> bool:
        """验证工具参数"""
        try:
            if tool_name == "get_enterprise_by_name":
                return "enterprise_name" in arguments
            elif tool_name == "get_enterprise_by_code":
                return "credit_code" in arguments
            elif tool_name == "verify_legal_representative":
                return "enterprise_name" in arguments and "legal_representative" in arguments
            elif tool_name == "verify_credit_code":
                return "enterprise_name" in arguments and "credit_code" in arguments
            elif tool_name == "verify_official_seal":
                return "enterprise_name" in arguments and "seal_name" in arguments
            return False
        except Exception as e:
            logger.error(f"Error validating arguments: {e}")
            return False


class IdentityCheckMCPTools(MCPToolBase):
    """身份核查 MCP 工具集"""
    
    def __init__(self):
        """初始化工具集"""
        super().__init__()
        self.service = get_identity_check_service()
        logger.info("Initialized IdentityCheckMCPTools")
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """返回可用的工具列表"""
        return [
            {
                "name": "verify_identity",
                "description": "验证身份信息（姓名和身份证号）",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "姓名"
                        },
                        "id_number": {
                            "type": "string",
                            "description": "身份证号"
                        }
                    },
                    "required": ["name", "id_number"]
                }
            },
            {
                "name": "get_identity_info",
                "description": "获取身份信息详情",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "id_number": {
                            "type": "string",
                            "description": "身份证号"
                        }
                    },
                    "required": ["id_number"]
                }
            },
            {
                "name": "check_blacklist",
                "description": "检查是否在黑名单中",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "id_number": {
                            "type": "string",
                            "description": "身份证号"
                        }
                    },
                    "required": ["id_number"]
                }
            }
        ]
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """调用指定的工具"""
        try:
            logger.info(f"Calling tool: {tool_name}")
            
            if not self.validate_arguments(tool_name, arguments):
                return MCPToolResult(
                    success=False,
                    error_message=f"Invalid arguments for tool '{tool_name}'"
                )
            
            if tool_name == "verify_identity":
                return await self._verify_identity(arguments)
            elif tool_name == "get_identity_info":
                return await self._get_identity_info(arguments)
            elif tool_name == "check_blacklist":
                return await self._check_blacklist(arguments)
            else:
                return MCPToolResult(
                    success=False,
                    error_message=f"Unknown tool: {tool_name}"
                )
        except Exception as e:
            return self.handle_error(e, tool_name, arguments)
    
    async def _verify_identity(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """验证身份"""
        name = arguments["name"]
        id_number = arguments["id_number"]
        result = self.service.verify_identity(name, id_number)
        
        return MCPToolResult(
            success=True,
            data=result.model_dump(mode='json'),
            metadata={
                "name": name,
                "id_number": id_number,
                "is_valid": result.is_valid
            }
        )
    
    async def _get_identity_info(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """获取身份信息"""
        id_number = arguments["id_number"]
        info = self.service.get_identity_info(id_number)
        
        if info:
            return MCPToolResult(
                success=True,
                data=info.model_dump(mode='json'),
                metadata={"id_number": id_number}
            )
        else:
            return MCPToolResult(
                success=False,
                error_message=f"No identity info found for id_number: {id_number}"
            )
    
    async def _check_blacklist(self, arguments: Dict[str, Any]) -> MCPToolResult:
        """检查黑名单"""
        id_number = arguments["id_number"]
        is_blacklisted = self.service.check_blacklist(id_number)
        
        data = {
            "id_number": id_number,
            "is_blacklisted": is_blacklisted,
            "message": "在黑名单中" if is_blacklisted else "不在黑名单中"
        }
        
        # 如果在黑名单中，获取详细记录
        if is_blacklisted:
            record = self.service.get_blacklist_record(id_number)
            if record:
                data["blacklist_record"] = record.model_dump(mode='json')
        
        return MCPToolResult(
            success=True,
            data=data,
            metadata={"id_number": id_number, "is_blacklisted": is_blacklisted}
        )
    
    def validate_arguments(self, tool_name: str, arguments: Dict[str, Any]) -> bool:
        """验证工具参数"""
        try:
            if tool_name == "verify_identity":
                return "name" in arguments and "id_number" in arguments
            elif tool_name in ["get_identity_info", "check_blacklist"]:
                return "id_number" in arguments
            return False
        except Exception as e:
            logger.error(f"Error validating arguments: {e}")
            return False


# 全局工具实例
_enterprise_tools = None
_identity_tools = None


def get_enterprise_mcp_tools() -> EnterpriseInfoMCPTools:
    """获取企业信息 MCP 工具实例"""
    global _enterprise_tools
    if _enterprise_tools is None:
        _enterprise_tools = EnterpriseInfoMCPTools()
    return _enterprise_tools


def get_identity_mcp_tools() -> IdentityCheckMCPTools:
    """获取身份核查 MCP 工具实例"""
    global _identity_tools
    if _identity_tools is None:
        _identity_tools = IdentityCheckMCPTools()
    return _identity_tools
