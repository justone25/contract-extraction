#!/usr/bin/env python3
"""
新的流式 API 路由
实现实时思考过程和工具调用展示
"""
import asyncio
import time
import json
import uuid
import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter(prefix="/streaming", tags=["流式API"])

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

    def create_mock_tool_calls(self, user_input: str, business_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """根据用户输入创建模拟工具调用"""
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


@router.get("/test-thinking")
async def test_thinking():
    """测试思考过程流式输出"""
    async def event_generator():
        try:
            optimizer = StreamingOptimizer()
            message_id = f"thinking_test_{int(time.time())}"

            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 结束标记
            end_data = {
                "type": "complete",
                "content": "思考过程测试完成",
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(end_data, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"思考过程测试出错: {e}", exc_info=True)
            error_data = {
                "type": "error",
                "error": str(e),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return EventSourceResponse(event_generator())


@router.post("/analyze-contract")
async def analyze_contract_streaming(request: Dict[str, Any]):
    """流式合同分析"""
    user_input = request.get("message", "")
    business_id = request.get("business_id")

    async def event_generator():
        try:
            optimizer = StreamingOptimizer()
            message_id = f"contract_analysis_{int(time.time())}"

            # 1. 流式输出思考过程
            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 2. 创建并流式输出工具调用
            tool_calls = optimizer.create_mock_tool_calls(user_input, business_id)
            async for data in optimizer.stream_tool_calls(tool_calls, message_id):
                yield data

            # 3. 流式输出最终分析报告
            analysis_response = f"""
# 📊 合同分析报告

## 📋 文档信息
- **业务编号**: {business_id or '未指定'}
- **分析时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}
- **文档类型**: 借款合同

## 🔍 分析结果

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

## 💡 AI 建议
1. 仔细阅读提前还款条款
2. 确保按时还款保持良好征信
3. 妥善保管所有合同文件

---
*本分析由 AI 智能系统生成，建议结合专业意见*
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


@router.get("/health")
async def streaming_health():
    """流式服务健康检查"""
    return {
        "status": "healthy",
        "service": "streaming-api",
        "version": "1.0.0",
        "features": [
            "实时思考过程展示",
            "工具调用实时展示",
            "流式文本输出",
            "完整事件追踪"
        ],
        "endpoints": [
            "/streaming/test-thinking - 思考过程测试",
            "/streaming/analyze-contract - 合同分析流式接口"
        ]
    }