#!/usr/bin/env python3
"""
测试 Agent 创建
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from agent import get_agent
from mcp.registry import get_registry

async def test():
    try:
        print("创建 Agent...")
        agent = await get_agent()
        print("✅ Agent 创建成功！")
        
        registry = get_registry()
        tools = registry.get_all_tools()
        print(f"✅ 注册表中有 {len(tools)} 个工具")
        
        for tool in tools:
            print(f"  - {tool.name}")
        
        return True
    except Exception as e:
        print(f"❌ 失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test())
    sys.exit(0 if success else 1)

