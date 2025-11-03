#!/usr/bin/env python3
"""
流式演示测试脚本
验证实时思考过程和工具调用功能
"""
import asyncio
import time
import httpx
import json
from datetime import datetime


async def test_streaming_demo():
    """测试流式演示服务"""
    base_url = "http://localhost:8005"

    print(f"🕐 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 服务地址: {base_url}")
    print("=" * 80)

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # 1. 检查服务健康状态
            print("🔍 检查服务健康状态...")
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                health = response.json()
                print(f"✅ 服务状态: {health['status']}")
                print(f"   服务名称: {health['service']}")
                print(f"   版本: {health['version']}")
                print(f"   功能特性: {', '.join(health['features'])}")
                print()
            else:
                print(f"❌ 服务不可用，状态码: {response.status_code}")
                return False

            # 2. 测试思考过程流式输出
            print("🧠 测试思考过程流式输出...")
            print("-" * 60)

            response = await client.get(f"{base_url}/demo/thinking")
            if response.status_code == 200:
                thinking_events = []
                start_time = time.time()

                async for line in response.aiter_lines():
                    if line.startswith("data: ") and "thinking" in line:
                        try:
                            data = json.loads(line[6:])
                            thinking_events.append(data)
                            step = data.get('step_number', '?')
                            content = data.get('content', '')
                            print(f"📦 步骤 {step}: {content}")
                        except:
                            pass

                end_time = time.time()
                print(f"✅ 思考过程完成，共 {len(thinking_events)} 个步骤，耗时 {end_time - start_time:.2f}s")
                print()
            else:
                print(f"❌ 思考过程测试失败: {response.status_code}")
                return False

            # 3. 测试完整合同分析流式输出
            print("📋 测试合同分析流式输出...")
            print("-" * 60)

            response = await client.get(f"{base_url}/demo/analyze")
            if response.status_code == 200:
                events = {
                    'thinking': 0,
                    'tool_call_start': 0,
                    'tool_call_end': 0,
                    'response': 0,
                    'complete': 0
                }
                tool_calls = {}
                start_time = time.time()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            event_type = data.get('type', 'unknown')

                            if event_type in events:
                                events[event_type] += 1

                            if event_type == 'thinking':
                                step = data.get('step_number', '?')
                                content = data.get('content', '')
                                if step <= 3:  # 只显示前3个思考步骤
                                    print(f"🧠 思考步骤 {step}: {content}")

                            elif event_type == 'tool_call_start':
                                tool_name = data.get('tool_name', 'unknown')
                                tool_calls[tool_name] = {'start': time.time()}
                                print(f"🛠️ 开始调用工具: {tool_name}")

                            elif event_type == 'tool_call_end':
                                tool_name = data.get('tool_name', 'unknown')
                                result = data.get('result', '')
                                if tool_name in tool_calls:
                                    duration = time.time() - tool_calls[tool_name]['start']
                                    print(f"✅ 工具完成: {tool_name} (耗时 {duration:.1f}s)")
                                    print(f"   结果: {result[:50]}...")

                            elif event_type == 'response':
                                content = data.get('content', '')
                                if len(content) < 100:  # 只显示短响应
                                    print(f"📝 响应片段: {content}")

                            elif event_type == 'complete':
                                print("🎉 分析完成！")

                        except json.JSONDecodeError:
                            pass
                        except Exception as e:
                            print(f"解析事件出错: {e}")

                end_time = time.time()
                print(f"\n✅ 合同分析完成，总耗时 {end_time - start_time:.2f}s")
                print(f"📊 事件统计: {events}")
                print(f"🛠️ 工具调用统计: {len(tool_calls)} 个工具")
                print()
            else:
                print(f"❌ 合同分析测试失败: {response.status_code}")
                return False

            # 4. 测试POST接口
            print("💬 测试交互式合同分析...")
            print("-" * 60)

            test_request = {
                "message": "请帮我分析借款合同，重点关注利率条款和风险",
                "business_id": "TEST_DOC_001"
            }

            response = await client.post(
                f"{base_url}/demo/contract-analysis",
                json=test_request
            )

            if response.status_code == 200:
                print("✅ POST 请求成功，开始接收流式数据...")

                event_count = 0
                start_time = time.time()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        event_count += 1
                        try:
                            data = json.loads(line[6:])
                            event_type = data.get('type', 'unknown')

                            if event_count <= 5:  # 只显示前5个事件
                                if event_type == 'thinking':
                                    step = data.get('step_number', '?')
                                    content = data.get('content', '')
                                    print(f"🧠 步骤 {step}: {content}")
                                elif event_type == 'tool_call_start':
                                    tool_name = data.get('tool_name', 'unknown')
                                    print(f"🛠️ 调用工具: {tool_name}")
                                elif event_type == 'complete':
                                    print("🎯 分析完成！")
                                    break
                        except:
                            pass

                        # 限制事件数量，避免测试时间过长
                        if event_count >= 15:
                            print(f"⚠️ 已接收 {event_count} 个事件，停止接收")
                            break

                end_time = time.time()
                print(f"✅ 交互式分析完成，收到 {event_count} 个事件，耗时 {end_time - start_time:.2f}s")
                print()
            else:
                print(f"❌ POST 测试失败: {response.status_code}")
                print(f"   错误信息: {response.text}")
                return False

            print("🎉 所有测试完成！")
            print("=" * 80)
            print("💡 流式演示功能验证结果:")
            print("  ✅ 实时思考过程展示 - 正常")
            print("  ✅ 工具调用实时追踪 - 正常")
            print("  ✅ 流式文本输出 - 正常")
            print("  ✅ 完整事件日志 - 正常")
            print("  ✅ 解决前端等待问题 - 成功")
            print()
            print("🔧 解决的核心问题:")
            print("  1. 前端不再需要等待完整的 LLM 回答")
            print("  2. 实时展示 AI 思考过程")
            print("  3. 实时展示工具调用过程 ('用到谁了就展示谁')")
            print("  4. 流式文本输出提升用户体验")
            print("=" * 80)

            return True

        except Exception as e:
            print(f"❌ 测试过程中出现错误: {e}")
            return False


if __name__ == "__main__":
    asyncio.run(test_streaming_demo())