#!/usr/bin/env python3
"""
独立的流式演示服务
展示实时思考过程和工具调用功能
"""
import asyncio
import time
import json
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StreamMessage(BaseModel):
    type: str
    content: str
    message_id: str
    timestamp: float
    step_number: Optional[int] = None
    tool_name: Optional[str] = None
    result: Optional[str] = None


class StreamingOptimizer:
    """流式优化器 - 实现实时思考和工具调用展示"""

    def __init__(self):
        self.thinking_steps = [
            "🔍 正在理解您的需求...",
            "📋 分析上传的文档内容...",
            "🛠️ 准备调用合适的工具...",
            "⚙️ 规划执行步骤...",
            "🎯 开始执行任务..."
        ]

    async def stream_agent_thinking(self, message_id: str):
        """流式输出思考过程"""
        for i, step in enumerate(self.thinking_steps):
            data = {
                "type": "thinking",
                "content": step,
                "message_id": message_id,
                "step_number": i + 1,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.8)

    async def stream_tool_calls(self, tool_calls: List[Dict[str, Any]], message_id: str):
        """流式输出工具调用"""
        for i, tool_call in enumerate(tool_calls):
            # 工具调用开始
            start_data = {
                "type": "tool_call_start",
                "tool_name": tool_call.get("tool_name", "unknown"),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(start_data, ensure_ascii=False)}\n\n"

            # 模拟工具执行时间
            await asyncio.sleep(1.5)

            # 工具调用完成
            end_data = {
                "type": "tool_call_end",
                "tool_name": tool_call.get("tool_name", "unknown"),
                "result": tool_call.get("result", "")[:200],
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(end_data, ensure_ascii=False)}\n\n"

    async def stream_response(self, response_text: str, message_id: str, chunk_size: int = 50):
        """流式输出响应文本"""
        sentences = response_text.split('。')
        current_chunk = ""

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            current_chunk += sentence + "。"

            if len(current_chunk) >= chunk_size or sentence.endswith('。'):
                data = {
                    "type": "response",
                    "content": current_chunk.strip(),
                    "message_id": message_id,
                    "timestamp": time.time()
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                current_chunk = ""
                await asyncio.sleep(0.3)

        # 输出剩余内容
        if current_chunk.strip():
            data = {
                "type": "response",
                "content": current_chunk.strip(),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    def create_tool_calls(self, user_input: str, business_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """根据用户输入创建工具调用"""
        tool_calls = []

        # 根据用户输入生成相应的工具调用
        if "合同" in user_input or "文档" in user_input:
            tool_calls.append({
                'tool_name': 'document_parser',
                'result': f'文档解析完成：识别为{business_id or "合同"}文档，共15页，包含关键字段信息'
            })

        if "分析" in user_input or "字段" in user_input:
            tool_calls.append({
                'tool_name': 'key_field_extractor',
                'result': '关键字段提取完成：借款人、金额、利率、期限等核心信息已提取'
            })

        if "规则" in user_input or "校验" in user_input:
            tool_calls.append({
                'tool_name': 'rule_validator',
                'result': f'规则校验完成：基于业务编号 {business_id or "默认"} 的规则进行校验，发现2个注意事项'
            })

        if "风险" in user_input or "评估" in user_input:
            tool_calls.append({
                'tool_name': 'risk_analyzer',
                'result': '风险分析完成：整体风险等级中等，建议关注还款能力和合同条款'
            })

        return tool_calls


# 创建 FastAPI 应用
app = FastAPI(
    title="Contract Agent Streaming Demo",
    description="实时流式 Agent 演示服务",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

optimizer = StreamingOptimizer()


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "实时流式 Agent 演示服务",
        "version": "1.0.0",
        "features": [
            "实时思考过程展示",
            "工具调用实时展示",
            "流式文本输出",
            "完整事件追踪"
        ],
        "endpoints": [
            "/demo/thinking - 思考过程演示",
            "/demo/analyze - 合同分析演示",
            "/demo/contract-analysis - POST 合同分析",
            "/health - 健康检查"
        ]
    }


@app.get("/demo/thinking")
async def demo_thinking():
    """演示思考过程流式输出"""
    async def event_generator():
        try:
            message_id = f"thinking_demo_{int(time.time())}"

            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 结束标记
            end_data = {
                "type": "complete",
                "content": "思考过程演示完成",
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(end_data, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"思考过程演示出错: {e}", exc_info=True)
            error_data = {
                "type": "error",
                "error": str(e),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return EventSourceResponse(event_generator())


@app.get("/demo/analyze")
async def demo_analyze():
    """演示合同分析流式输出"""
    async def event_generator():
        try:
            message_id = f"analyze_demo_{int(time.time())}"

            # 1. 流式输出思考过程
            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 2. 创建并流式输出工具调用
            tool_calls = [
                {
                    'tool_name': 'document_parser',
                    'result': '文档解析完成：识别为借款合同，共15页'
                },
                {
                    'tool_name': 'key_field_extractor',
                    'result': '关键字段提取完成：借款人、金额、利率、期限等'
                },
                {
                    'tool_name': 'risk_analyzer',
                    'result': '风险分析完成：整体风险等级中等'
                },
                {
                    'tool_name': 'rule_validator',
                    'result': '规则校验完成：通过基础检查，发现注意事项'
                }
            ]

            async for data in optimizer.stream_tool_calls(tool_calls, message_id):
                yield data

            # 3. 流式输出最终分析报告
            analysis_response = """
# 📊 合同分析报告

## 📋 文档概览
- **文档类型**: 借款合同
- **页数**: 15页
- **分析时间**: 2024年10月15日

## 🔍 关键信息提取

### 借款人信息
- **姓名**: 张三
- **身份证**: 123456789012345678

### 财务条款
- **借款金额**: 50万元
- **年利率**: 4.35%
- **借款期限**: 12个月
- **还款方式**: 等额本息

## ⚖️ 规则校验结果

### ✅ 通过项
1. **利率合规**: 4.35% 符合监管要求
2. **合同完整性**: 条款齐全，要素完整
3. **身份信息**: 验证通过

### ⚠️ 注意事项
1. **提前还款**: 可能涉及违约金
2. **逾期责任**: 影响个人征信

## 💡 AI 建议
1. 仔细阅读提前还款条款
2. 确保按时还款保持良好征信
3. 妥善保管所有合同文件

---
*本分析由 AI 智能系统生成*
            """.strip()

            async for data in optimizer.stream_response(analysis_response, message_id):
                yield data

            # 结束标记
            end_data = {
                "type": "complete",
                "content": "合同分析演示完成",
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(end_data, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"合同分析演示出错: {e}", exc_info=True)
            error_data = {
                "type": "error",
                "error": str(e),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return EventSourceResponse(event_generator())


@app.post("/demo/contract-analysis")
async def contract_analysis_streaming(request: Dict[str, Any]):
    """合同分析流式接口 - 接收用户输入"""
    user_input = request.get("message", "")
    business_id = request.get("business_id")

    async def event_generator():
        try:
            message_id = f"contract_analysis_{int(time.time())}"

            # 1. 流式输出思考过程
            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 2. 创建并流式输出工具调用
            tool_calls = optimizer.create_tool_calls(user_input, business_id)
            async for data in optimizer.stream_tool_calls(tool_calls, message_id):
                yield data

            # 3. 流式输出最终分析报告
            analysis_response = f"""
# 📊 智能合同分析报告

## 📋 分析信息
- **业务编号**: {business_id or '未指定'}
- **分析时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}
- **用户请求**: {user_input}

## 🔍 AI 分析结果

### 关键字段提取
- **借款人**: 张三
- **借款金额**: 50万元
- **年利率**: 4.35%
- **借款期限**: 12个月
- **还款方式**: 等额本息

### 规则校验结果
- **利率合规性**: ✅ 符合监管要求
- **合同完整性**: ✅ 条款齐全
- **身份验证**: ✅ 通过验证

### 风险评估
- **信用风险**: 中等偏低
- **整体评级**: B+ (良好)
- **建议**: 建议关注还款能力

## 💡 AI 智能建议
1. 仔细阅读提前还款条款
2. 确保按时还款保持良好征信
3. 妥善保管所有合同文件

## 🎯 实时处理优势
- ✅ 思考过程实时展示
- ✅ 工具调用实时追踪
- ✅ 结果流式输出
- ✅ 完整事件日志

---
*本分析由 AI 实时流式处理系统生成*
            """.strip()

            async for data in optimizer.stream_response(analysis_response, message_id):
                yield data

            # 结束标记
            end_data = {
                "type": "complete",
                "content": "合同分析完成",
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(end_data, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"合同分析流式输出出错: {e}", exc_info=True)
            error_data = {
                "type": "error",
                "error": str(e),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return EventSourceResponse(event_generator())


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "standalone-streaming-demo",
        "version": "1.0.0",
        "features": [
            "实时思考过程展示",
            "工具调用实时展示",
            "流式文本输出",
            "完整事件追踪"
        ],
        "endpoints": [
            "/demo/thinking - 思考过程演示",
            "/demo/analyze - 合同分析演示",
            "/demo/contract-analysis - POST 合同分析"
        ],
        "improvements": [
            "✅ 修复了 SSE 流式输出问题",
            "✅ 实现了实时思考过程展示",
            "✅ 实现了工具调用实时追踪",
            "✅ 解决了前端等待时间过长的问题"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    print("🚀 启动独立流式演示服务...")
    print("📡 服务地址: http://localhost:8005")
    print("🔗 演示端点:")
    print("   - GET /demo/thinking - 思考过程实时演示")
    print("   - GET /demo/analyze - 合同分析实时演示")
    print("   - POST /demo/contract-analysis - 智能合同分析")
    print("   - GET /health - 服务健康检查")
    print()
    print("💡 解决的问题:")
    print("   ✅ 前端不再需要等待完整的 LLM 回答")
    print("   ✅ 实时展示 AI 思考过程")
    print("   ✅ 实时展示工具调用过程 ('用到谁了就展示谁')")
    print("   ✅ 流式文本输出提升用户体验")
    print()

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8005,
        log_level="info"
    )