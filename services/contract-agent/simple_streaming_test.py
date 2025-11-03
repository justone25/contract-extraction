#!/usr/bin/env python3
"""
简化的流式 Agent 测试
独立运行，不依赖复杂的路由系统
"""
import asyncio
import time
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from utils.sse_streaming import get_sse_optimizer
from agent import get_agent
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建简单的 FastAPI 应用
app = FastAPI(title="简单流式Agent测试")


@app.get("/")
async def root():
    """根路径"""
    return {"message": "流式 Agent 测试服务", "endpoints": ["/test-stream", "/test-real-agent"]}


@app.get("/test-stream")
async def test_stream():
    """测试流式输出"""
    async def event_generator():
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
# 合同分析报告

## 📋 文档概览
- **文档类型**: 借款合同
- **页数**: 15页
- **创建日期**: 2024年10月1日

## 🔍 字段提取结果

### 基本信息
- **借款人**: 张三
- **身份证号**: 123456789012345678
- **联系电话**: 13800138000
- **联系地址**: 北京市朝阳区xxx街道xxx号

### 财务信息
- **借款金额**: 50万元人民币
- **借款期限**: 12个月
- **年利率**: 4.35%
- **还款方式**: 等额本息还款

### 担保信息
- **担保方式**: 信用担保
- **担保人**: 李四
- **担保金额**: 50万元

## ⚖️ 规则校验结果

### ✅ 通过的检查项
1. **利率合规性**: 年利率4.35%符合监管要求
2. **还款计划**: 还款安排合理
3. **身份信息**: 借款人身份信息完整

### ⚠️ 需要注意的条款
1. **提前还款**: 提前还款可能需要支付违约金
2. **逾期责任**: 逾期将影响个人征信
3. **争议解决**: 争议通过法院诉讼解决

## 💡 建议

1. **重点关注**: 仔细阅读提前还款条款
2. **风险控制**: 确保按时还款，避免逾期
3. **文件保存**: 妥善保管所有合同文件

如有其他问题，请随时咨询！

---

*本分析由AI自动生成，仅供参考。如需专业法律建议，请咨询专业律师。*
            """.strip()

            async for sse_data in sse_optimizer.stream_response(test_response, message_id):
                yield sse_data

        except Exception as e:
            logger.error(f"流式输出出错: {e}", exc_info=True)
            yield f"data: {{\"type\": \"error\", \"error\": \"{str(e)}\", \"message_id\": \"test\"}}\n\n"

    return EventSourceResponse(event_generator())


@app.get("/test-real-agent")
async def test_real_agent():
    """测试真实 Agent 流式输出"""
    async def event_generator():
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
                default_response = "抱歉，我暂时无法处理您的请求。请稍后重试或联系管理员。"
                async for sse_data in sse_optimizer.stream_response(default_response, message_id):
                    yield sse_data

        except Exception as e:
            logger.error(f"真实 Agent 流式输出出错: {e}", exc_info=True)
            yield f"data: {{\"type\": \"error\", \"error\": \"{str(e)}\", \"message_id\": \"real_test\"}}\n\n"

    return EventSourceResponse(event_generator())


async def _execute_agent_sync(agent, user_input: str) -> str:
    """同步执行 Agent"""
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


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "simple-streaming-test",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    print("🚀 启动简单流式 Agent 测试服务...")
    print("📡 访问地址: http://localhost:8001")
    print("🔗 测试端点:")
    print("   - GET /test-stream - 测试模拟流式输出")
    print("   - GET /test-real-agent - 测试真实 Agent 流式输出")
    print("   - GET /health - 健康检查")
    print()

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )