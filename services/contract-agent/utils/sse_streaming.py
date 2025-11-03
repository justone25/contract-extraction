"""
SSE 流式响应优化器
提供实时思考和工具调用流式输出
"""
import asyncio
import time
import logging
from typing import AsyncGenerator, Dict, Any, List, Optional
from api.models import SSEMessage

logger = logging.getLogger(__name__)


class SSEStreamingOptimizer:
    """SSE 流式响应优化器"""

    def __init__(self):
        """初始化 SSE 流式优化器"""
        self.thinking_steps = [
            "🔍 正在理解您的需求...",
            "📋 分析输入内容...",
            "🛠️ 准备调用合适的工具...",
            "⚙️ 规划执行步骤...",
            "🎯 开始执行任务..."
        ]

    async def stream_agent_thinking(
        self,
        message_id: str
    ) -> AsyncGenerator[str, None]:
        """流式输出思考过程"""
        for i, step in enumerate(self.thinking_steps):
            yield f"data: {SSEMessage(type='thinking', content=step, message_id=message_id, step_number=i+1).model_dump_json()}\n\n"
            await asyncio.sleep(0.8)

    async def stream_tool_calls(
        self,
        tool_calls: List[Dict[str, Any]],
        message_id: str
    ) -> AsyncGenerator[str, None]:
        """流式输出工具调用"""
        for i, tool_call in enumerate(tool_calls):
            # 工具调用开始
            yield f"data: {SSEMessage(type='tool_call_start', tool_name=tool_call.get('tool_name', 'unknown'), message_id=message_id).model_dump_json()}\n\n"

            # 模拟工具执行时间
            await asyncio.sleep(1.5)

            # 工具调用完成
            tool_result = tool_call.get('result', '')
            yield f"data: {SSEMessage(type='tool_call_end', tool_name=tool_call.get('tool_name', 'unknown'), result=tool_result[:200], message_id=message_id).model_dump_json()}\n\n"

    async def stream_response(
        self,
        response_text: str,
        message_id: str,
        chunk_size: int = 50
    ) -> AsyncGenerator[str, None]:
        """流式输出响应文本"""

        # 分段输出响应
        sentences = response_text.split('。')
        current_chunk = ""

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            current_chunk += sentence + "。"

            if len(current_chunk) >= chunk_size or sentence.endswith('。'):
                yield f"data: {SSEMessage(type='response', content=current_chunk.strip(), message_id=message_id).model_dump_json()}\n\n"
                current_chunk = ""
                await asyncio.sleep(0.3)

        # 输出剩余内容
        if current_chunk.strip():
            yield f"data: {SSEMessage(type='response', content=current_chunk.strip(), message_id=message_id).model_dump_json()}\n\n"

    async def create_mock_tool_calls(
        self,
        user_input: str,
        business_id: Optional[str] = None,
        uploaded_documents: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        """创建模拟工具调用（用于演示）"""
        tool_calls = []

        # 根据用户输入生成相应的工具调用
        if uploaded_documents:
            tool_calls.append({
                'tool_name': 'document_query',
                'result': f'成功查询到 {len(uploaded_documents)} 个文档'
            })

        if business_id:
            tool_calls.append({
                'tool_name': 'field_extract',
                'result': f'从业务编号 {business_id} 提取字段完成'
            })

        if uploaded_documents or business_id:
            tool_calls.append({
                'tool_name': 'run_rules',
                'result': '规则校验完成，发现 3 个需要注意的条款'
            })

        return tool_calls


# 全局 SSE 流式优化器
sse_optimizer = SSEStreamingOptimizer()


def get_sse_optimizer() -> SSEStreamingOptimizer:
    """获取全局 SSE 流式优化器"""
    return sse_optimizer