#!/usr/bin/env python3
"""
测试工具发现和注册
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from mcp.discovery import discover_all_tools
from mcp.tool_wrapper import create_crewai_tool
from mcp.registry import get_registry
from config import MCP_SERVICES

async def test():
    print("=" * 60)
    print("工具发现和注册测试")
    print("=" * 60)
    
    # 1. 检查 MCP 服务配置
    print("\n1. MCP 服务配置:")
    for name, config in MCP_SERVICES.items():
        print(f"  - {name}: {config['url']}")
    
    # 2. 发现工具
    print("\n2. 发现工具...")
    try:
        mcp_tools = await discover_all_tools()
        print(f"   发现 {len(mcp_tools)} 个工具")
        for tool_def, service_url in mcp_tools:
            print(f"   - {tool_def.get('name', 'unknown')} from {service_url}")
    except Exception as e:
        print(f"   ❌ 工具发现失败: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 3. 创建和注册工具
    print("\n3. 创建和注册工具...")
    registry = get_registry()
    created_count = 0
    registered_count = 0
    
    for tool_def, service_url in mcp_tools:
        try:
            # 找到服务名称
            service_name = None
            for name, config in MCP_SERVICES.items():
                if config["url"] == service_url:
                    service_name = name
                    break
            
            if not service_name:
                service_name = service_url
            
            # 创建工具
            tool = create_crewai_tool(tool_def, service_url)
            created_count += 1
            print(f"   ✅ 创建工具: {tool.name}")
            
            # 注册工具
            registry.register_tool(service_name, tool)
            registered_count += 1
            print(f"   ✅ 注册工具: {tool.name} -> {service_name}")
            
        except Exception as e:
            print(f"   ❌ 创建工具失败 {tool_def.get('name', 'unknown')}: {e}")
            import traceback
            traceback.print_exc()
    
    # 4. 检查注册表
    print(f"\n4. 注册表状态:")
    print(f"   创建了 {created_count} 个工具")
    print(f"   注册了 {registered_count} 个工具")
    print(f"   注册表中有 {len(registry.get_all_tools())} 个工具")
    
    tools = registry.get_all_tools()
    for tool in tools:
        print(f"   - {tool.name}: {tool.description[:50]}...")

if __name__ == "__main__":
    asyncio.run(test())

