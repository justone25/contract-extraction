"""
MCP 工具注册表
管理所有发现的工具
"""
from typing import Dict, List, Optional
from crewai.tools import BaseTool


class ToolRegistry:
    """工具注册表"""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._tools_by_service: Dict[str, List[str]] = {}
    
    def register_tool(self, service_name: str, tool: BaseTool):
        """
        注册工具
        
        Args:
            service_name: 服务名称
            tool: CrewAI Tool 实例
        """
        tool_name = tool.name
        self._tools[tool_name] = tool
        
        if service_name not in self._tools_by_service:
            self._tools_by_service[service_name] = []
        
        if tool_name not in self._tools_by_service[service_name]:
            self._tools_by_service[service_name].append(tool_name)
    
    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """
        获取工具
        
        Args:
            tool_name: 工具名称
        
        Returns:
            BaseTool 实例或 None
        """
        return self._tools.get(tool_name)
    
    def get_all_tools(self) -> List[BaseTool]:
        """
        获取所有工具
        
        Returns:
            工具列表
        """
        return list(self._tools.values())
    
    def get_tools_by_service(self, service_name: str) -> List[BaseTool]:
        """
        获取指定服务的工具
        
        Args:
            service_name: 服务名称
        
        Returns:
            工具列表
        """
        tool_names = self._tools_by_service.get(service_name, [])
        return [self._tools[name] for name in tool_names if name in self._tools]
    
    def clear(self):
        """清空注册表"""
        self._tools.clear()
        self._tools_by_service.clear()


# 全局工具注册表实例
_registry = ToolRegistry()


def get_registry() -> ToolRegistry:
    """获取全局工具注册表"""
    return _registry

