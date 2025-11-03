"""
测试流式 Agent 的 API 路由
"""
import logging
import asyncio
import time
from typing import AsyncGenerator
from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse
from api.models import SSEMessage
from utils.sse_streaming import get_sse_optimizer
from agent import get_agent

logger = logging.getLogger(__name__)

# 创建测试路由
test_router = APIRouter(prefix="/test", tags=["test"])


@test_router.get("/streaming-test")
async def test_streaming():
    """测试流式输出"""
    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            sse_optimizer = get_sse_optimizer()
            message_id = f"test_{int(time.time())}"

            # 1. 流式输出思考过程
            async for sse_data in sse_optimizer.stream_agent_thinking(message_id):
                yield sse_data

            # 2. 创建模拟工具调用
            tool_calls = [
                {
                    'tool_name': 'document_query',
                    'result': '成功查询到文档信息'
                },
                {
                    'tool_name': 'field_extract',
                    'result': '字段提取完成，发现 5 个关键字段'
                },
                {
                    'tool_name': 'run_rules',
                    'result': '规则校验完成，发现 2 个需要注意的条款'
                }
            ]

            # 3. 流式输出工具调用
            async for sse_data in sse_optimizer.stream_tool_calls(tool_calls, message_id):
                yield sse_data

            # 4. 流式输出响应
            test_response = """
根据您提供的文档，我已经完成了以下分析：

## 文档分析结果

### 1. 文档信息
- 文档类型：合同文档
- 页数：15页
- 主要内容：借款合同条款

### 2. 字段提取结果
- 借款人：张三
- 借款金额：50万元
- 借款期限：12个月
- 年利率：4.35%
- 担保方式：信用担保

### 3. 规则校验结果
- ✅ 利率合规性检查通过
- ⚠️ 发现担保条款可能需要补充
- ✅ 还款计划符合要求

### 4. 建议
建议重点关注担保条款的完善，确保风险控制措施到位。

如有其他问题，请随时咨询！
            """.strip()

            async for sse_data in sse_optimizer.stream_response(test_response, message_id):
                yield sse_data

        except Exception as e:
            logger.error(f"测试流式输出出错: {e}", exc_info=True)
            yield f"data: {SSEMessage(type='error', error=str(e), message_id='test').model_dump_json()}\n\n"

    return EventSourceResponse(event_generator())


@test_router.get("/real-agent-test")
async def test_real_agent():
    """测试真实 Agent 流式输出"""
    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            sse_optimizer = get_sse_optimizer()
            agent = await get_agent()
            message_id = f"real_test_{int(time.time())}"

            test_input = "请帮我分析这个借款合同，提取关键字段并进行规则校验。"

            # 1. 流式输出思考过程
            async for sse_data in sse_optimizer.stream_agent_thinking(message_id):
                yield sse_data

            # 2. 流式输出工具调用（模拟）
            tool_calls = await sse_optimizer.create_mock_tool_calls(test_input)
            async for sse_data in sse_optimizer.stream_tool_calls(tool_calls, message_id):
                yield sse_data

            # 3. 执行真实 Agent
            result_text = await _execute_agent_sync(agent, test_input)

            # 4. 流式输出最终响应
            if result_text:
                async for sse_data in sse_optimizer.stream_response(result_text, message_id):
                    yield sse_data
            else:
                default_response = "抱歉，暂时无法处理您的请求。"
                async for sse_data in sse_optimizer.stream_response(default_response, message_id):
                    yield sse_data

        except Exception as e:
            logger.error(f"测试真实 Agent 流式输出出错: {e}", exc_info=True)
            yield f"data: {SSEMessage(type='error', error=str(e), message_id='real_test').model_dump_json()}\n\n"

    return EventSourceResponse(event_generator())


@test_router.get("/performance-test")
async def test_performance():
    """性能测试 API"""
    try:
        import psutil
        import time

        start_time = time.time()

        # 获取系统信息
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        process = psutil.Process()
        process_memory = process.memory_info()

        # 模拟一些工作
        result = []
        for i in range(1000):
            result.append(i * i)

        end_time = time.time()

        return {
            "status": "success",
            "performance": {
                "execution_time": end_time - start_time,
                "system_cpu": cpu_percent,
                "system_memory": {
                    "percent": memory.percent,
                    "used_mb": memory.used / 1024 / 1024,
                    "available_mb": memory.available / 1024 / 1024
                },
                "process_memory": {
                    "rss_mb": process_memory.rss / 1024 / 1024,
                    "vms_mb": process_memory.vms / 1024 / 1024
                }
            },
            "calculations": len(result)
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


async def _execute_agent_sync(agent, user_input: str) -> str:
    """同步执行 Agent（从主文件复制的辅助函数）"""
    try:
        from crewai import Task, Crew

        # 创建 Task 对象
        task = Task(
            description=user_input,
            expected_output="一个清晰的、有帮助的回答",
            agent=agent
        )

        # 创建 Crew 并执行
        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )

        # 异步执行 Crew
        result = await crew.kickoff_async()

        # 提取结果文本
        result_text = None
        if hasattr(result, 'raw') and result.raw:
            result_text = result.raw
        elif hasattr(result, 'tasks_output') and result.tasks_output:
            if isinstance(result.tasks_output, list) and len(result.tasks_output) > 0:
                task_output = result.tasks_output[0]
                if hasattr(task_output, 'output') and task_output.output:
                    result_text = task_output.output
                elif hasattr(task_output, 'raw') and task_output.raw:
                    result_text = task_output.raw
                else:
                    result_text = str(task_output)
        elif hasattr(result, 'output') and result.output:
            result_text = result.output
        else:
            result_text = str(result)

        # 确保结果不为空
        if not result_text:
            result_text = "抱歉，我暂时无法处理您的请求。"

        logger.info(f"Agent 执行完成，结果长度: {len(result_text)}")
        return result_text

    except Exception as e:
        logger.error(f"Agent 执行失败: {e}", exc_info=True)
        return f"执行过程中出现错误: {str(e)}"