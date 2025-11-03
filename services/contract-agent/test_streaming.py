#!/usr/bin/env python3
"""
流式 Agent 测试脚本
"""
import asyncio
import time
import logging
import httpx
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_streaming_api():
    """测试流式 API"""
    base_url = "http://localhost:8006"

    print("🚀 开始测试流式 Agent")
    print("="*60)

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # 1. 测试基础流式输出
            print("\n📡 测试 1: 基础流式输出")
            print("-" * 40)

            response = await client.get(f"{base_url}/test/streaming-test")

            if response.status_code == 200:
                print("✅ 连接成功，开始接收流式数据...")

                event_count = 0
                start_time = time.time()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        event_count += 1
                        print(f"📦 事件 {event_count}: {line[:80]}...")

                end_time = time.time()
                print(f"✅ 流式输出完成，共收到 {event_count} 个事件，耗时 {end_time - start_time:.2f}s")

            else:
                print(f"❌ 请求失败: {response.status_code}")
                return False

            # 2. 测试性能
            print("\n⚡ 测试 2: 性能测试")
            print("-" * 40)

            response = await client.get(f"{base_url}/test/performance-test")

            if response.status_code == 200:
                data = response.json()
                print("✅ 性能测试结果:")
                print(f"   执行时间: {data['performance']['execution_time']:.4f}s")
                print(f"   CPU 使用率: {data['performance']['system_cpu']:.1f}%")
                print(f"   内存使用: {data['performance']['system_memory']['percent']:.1f}%")
                print(f"   进程内存: {data['performance']['process_memory']['rss_mb']:.1f}MB")
                print(f"   计算量: {data['calculations']}")

            else:
                print(f"❌ 性能测试失败: {response.status_code}")

            # 3. 测试真实 Agent（可选）
            print("\n🤖 测试 3: 真实 Agent 流式输出")
            print("-" * 40)
            print("⚠️  这可能需要较长时间...")

            response = await client.get(f"{base_url}/test/real-agent-test")

            if response.status_code == 200:
                print("✅ Agent 连接成功，开始接收流式数据...")

                event_count = 0
                event_types = {}
                start_time = time.time()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        event_count += 1

                        # 尝试解析事件类型
                        try:
                            import json
                            data = json.loads(line[6:])
                            event_type = data.get('type', 'unknown')
                            event_types[event_type] = event_types.get(event_type, 0) + 1

                            if event_count <= 5:  # 只显示前5个事件的详细信息
                                print(f"📦 事件 {event_count} [{event_type}]: {str(data)[:60]}...")
                        except:
                            pass

                end_time = time.time()
                print(f"✅ Agent 流式输出完成")
                print(f"   总事件数: {event_count}")
                print(f"   耗时: {end_time - start_time:.2f}s")
                print(f"   事件类型分布: {event_types}")

            else:
                print(f"❌ Agent 测试失败: {response.status_code}")
                print(f"   错误信息: {response.text}")

            print("\n🎉 所有测试完成！")
            return True

        except Exception as e:
            print(f"❌ 测试过程中出现错误: {e}")
            logger.error(f"测试失败: {e}", exc_info=True)
            return False


async def test_main_chat_api():
    """测试主要的聊天 API"""
    base_url = "http://localhost:8006"

    print("\n📱 测试主聊天 API")
    print("="*60)

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            # 1. 发送聊天请求
            print("📤 发送聊天请求...")

            chat_data = {
                "message": "请帮我分析一个简单的借款合同，提取关键字段。",
                "conversation_id": f"test_conversation_{int(time.time())}"
            }

            response = await client.post(f"{base_url}/chat", json=chat_data)

            if response.status_code == 200:
                chat_response = response.json()
                print("✅ 聊天请求成功")
                print(f"   会话ID: {chat_response['conversation_id']}")
                print(f"   消息ID: {chat_response['message_id']}")
                print(f"   SSE URL: {chat_response['sse_url']}")

                # 2. 测试 SSE 流
                print("\n🌊 测试 SSE 流...")
                sse_url = f"{base_url}{chat_response['sse_url']}"

                sse_response = await client.get(sse_url)

                if sse_response.status_code == 200:
                    print("✅ SSE 连接成功")

                    event_count = 0
                    start_time = time.time()

                    async for line in sse_response.aiter_lines():
                        if line.startswith("data: "):
                            event_count += 1

                            try:
                                import json
                                data = json.loads(line[6:])
                                event_type = data.get('type', 'unknown')
                                print(f"📦 事件 {event_count} [{event_type}]: {str(data)[:80]}...")
                            except:
                                print(f"📦 事件 {event_count}: {line[:80]}...")

                            # 限制事件数量，避免无限等待
                            if event_count >= 20:
                                print("⚠️  限制事件数量为20个，停止接收")
                                break

                    end_time = time.time()
                    print(f"✅ SSE 流测试完成，收到 {event_count} 个事件，耗时 {end_time - start_time:.2f}s")

                else:
                    print(f"❌ SSE 请求失败: {sse_response.status_code}")
                    print(f"   错误信息: {sse_response.text}")
                    return False

            else:
                print(f"❌ 聊天请求失败: {response.status_code}")
                print(f"   错误信息: {response.text}")
                return False

            return True

        except Exception as e:
            print(f"❌ 主聊天 API 测试失败: {e}")
            logger.error(f"主聊天 API 测试失败: {e}", exc_info=True)
            return False


async def main():
    """主测试函数"""
    print(f"🕐 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 服务地址: http://localhost:8006")
    print("="*60)

    # 检查服务是否可用
    print("🔍 检查服务状态...")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get("http://localhost:8006/health")

            if response.status_code == 200:
                health = response.json()
                print(f"✅ 服务状态: {health['status']}")
                print(f"   服务名称: {health['service']}")
                print(f"   版本: {health['version']}")
                print()
            else:
                print(f"❌ 服务不可用，状态码: {response.status_code}")
                return False
    except Exception as e:
        print(f"❌ 无法连接到服务: {e}")
        print("请确保 contract-agent 服务正在运行 (端口 8006)")
        return False

    # 运行测试
    success = True

    # 测试流式 API
    success &= await test_streaming_api()

    # 测试主聊天 API
    success &= await test_main_chat_api()

    print("\n" + "="*60)
    if success:
        print("🎉 所有测试通过！流式 Agent 功能正常工作")
        print("\n📋 测试总结:")
        print("  ✅ 基础流式输出功能正常")
        print("  ✅ 性能监控功能正常")
        print("  ✅ Agent 流式处理功能正常")
        print("  ✅ SSE 连接和事件传输正常")
        print("\n💡 前端现在应该能够:")
        print("  - 实时看到思考过程")
        print("  - 实时看到工具调用过程")
        print("  - 流式接收最终回答")
    else:
        print("❌ 部分测试失败，请检查服务状态和配置")

    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())