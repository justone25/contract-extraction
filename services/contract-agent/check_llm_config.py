#!/usr/bin/env python3
"""
快速检查 LLM 配置和连接
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config import settings
from langchain_openai import ChatOpenAI

def check_config():
    """检查配置"""
    print("=" * 50)
    print("Contract Agent LLM 配置检查")
    print("=" * 50)
    print(f"API URL: {settings.CONTRACT_AGENT_LLM_API_URL}")
    print(f"Model: {settings.CONTRACT_AGENT_LLM_MODEL}")
    print(f"Max Tokens: {settings.CONTRACT_AGENT_LLM_MAX_TOKENS}")
    print(f"Temperature: {settings.CONTRACT_AGENT_LLM_TEMPERATURE}")
    print(f"API Key: {settings.CONTRACT_AGENT_LLM_API_KEY[:20]}..." if settings.CONTRACT_AGENT_LLM_API_KEY else "API Key: ❌ 未设置")
    print()

def test_llm_connection():
    """测试 LLM 连接"""
    if not settings.CONTRACT_AGENT_LLM_API_KEY:
        print("❌ API Key 未设置，无法测试连接")
        return False
    
    print("测试 LLM 连接...")
    try:
        llm = ChatOpenAI(
            model=settings.CONTRACT_AGENT_LLM_MODEL,
            base_url=settings.CONTRACT_AGENT_LLM_API_URL,
            api_key=settings.CONTRACT_AGENT_LLM_API_KEY,
            temperature=settings.CONTRACT_AGENT_LLM_TEMPERATURE,
            max_tokens=100,  # 测试时使用较小的 token 数
        )
        
        response = llm.invoke("你好，请回复'连接成功'")
        print(f"✅ 连接成功！")
        print(f"响应: {response.content}")
        return True
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

if __name__ == "__main__":
    check_config()
    if test_llm_connection():
        print("\n✅ 配置检查通过！")
        sys.exit(0)
    else:
        print("\n❌ 配置检查失败，请检查 API Key 和网络连接")
        sys.exit(1)

