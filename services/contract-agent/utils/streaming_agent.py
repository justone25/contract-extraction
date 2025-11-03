"""
实时流式 Agent 处理器
提供实时的思考过程和工具调用流式输出
"""
import asyncio
import time
import logging
import re
from typing import AsyncGenerator, Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from crewai import Agent, Task, Crew
from enum import Enum

logger = logging.getLogger(__name__)


class StreamEventType(Enum):
    """流式事件类型"""
    THINKING_START = "thinking_start"
    THINKING_STEP = "thinking_step"
    THINKING_END = "thinking_end"
    TOOL_CALL_START = "tool_call_start"
    TOOL_CALL_END = "tool_call_end"
    TOOL_RESULT = "tool_result"
    RESPONSE_START = "response_start"
    RESPONSE_CHUNK = "response_chunk"
    RESPONSE_END = "response_end"
    ERROR = "error"


@dataclass
class StreamEvent:
    """流式事件数据结构"""
    type: StreamEventType
    content: str
    tool_name: Optional[str] = None
    step_number: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: float = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()


class StreamingAgentProcessor:
    """实时流式 Agent 处理器"""

    def __init__(
        self,
        enable_thinking_stream: bool = True,
        enable_tool_stream: bool = True,
        enable_response_stream: bool = True,
        chunk_size: int = 50
    ):
        """
        初始化流式 Agent 处理器

        Args:
            enable_thinking_stream: 是否启用思考过程流式输出
            enable_tool_stream: 是否启用工具调用流式输出
            enable_response_stream: 是否启用响应流式输出
            chunk_size: 响应分块大小
        """
        self.enable_thinking_stream = enable_thinking_stream
        self.enable_tool_stream = enable_tool_stream
        self.enable_response_stream = enable_response_stream
        self.chunk_size = chunk_size

        # 流式回调
        self.event_callback: Optional[Callable[[StreamEvent], None]] = None

    def set_event_callback(self, callback: Callable[[StreamEvent], None]):
        """设置事件回调函数"""
        self.event_callback = callback

    def _emit_event(self, event: StreamEvent):
        """发送流式事件"""
        if self.event_callback:
            self.event_callback(event)

    async def process_agent_streaming(
        self,
        agent: Agent,
        user_input: str,
        task_description: Optional[str] = None
    ) -> AsyncGenerator[StreamEvent, None]:
        """
        处理 Agent 并实时流式输出事件

        Args:
            agent: CrewAI Agent 实例
            user_input: 用户输入
            task_description: 任务描述

        Yields:
            StreamEvent: 流式事件
        """
        try:
            # 1. 思考阶段
            if self.enable_thinking_stream:
                yield StreamEvent(
                    type=StreamEventType.THINKING_START,
                    content="🤔 正在分析您的请求..."
                )

                # 模拟思考步骤
                async for thinking_event in self._generate_thinking_stream(user_input):
                    yield thinking_event

                yield StreamEvent(
                    type=StreamEventType.THINKING_END,
                    content="✅ 思考完成，开始执行任务..."
                )

            # 2. 任务执行阶段
            task_description = task_description or "分析用户输入并提供有用的回答"

            yield StreamEvent(
                type=StreamEventType.TASK_START,
                content=f"🎯 开始执行任务: {task_description}"
            )

            # 3. Agent 执行
            task = Task(
                description=user_input,
                expected_output="一个清晰的、有帮助的回答",
                agent=agent
            )

            crew = Crew(
                agents=[agent],
                tasks=[task],
                verbose=True
            )

            # 异步执行 Crew
            result = await crew.kickoff_async()

            # 4. 处理结果
            yield StreamEvent(
                type=StreamEventType.RESPONSE_START,
                content="💬 生成回答中..."
            )

            # 提取结果文本
            result_text = self._extract_result_text(result)

            # 流式输出响应
            if self.enable_response_stream and result_text:
                async for response_event in self._stream_response(result_text):
                    yield response_event

            yield StreamEvent(
                type=StreamEventType.RESPONSE_END,
                content="✅ 任务完成"
            )

        except Exception as e:
            logger.error(f"Agent 流式处理出错: {e}", exc_info=True)
            yield StreamEvent(
                type=StreamEventType.ERROR,
                content=f"❌ 处理过程中出现错误: {str(e)}"
            )

    async def _generate_thinking_stream(
        self,
        user_input: str
    ) -> AsyncGenerator[StreamEvent, None]:
        """生成思考过程流式输出"""

        thinking_steps = [
            "🔍 正在理解用户需求...",
            "📋 分析输入内容和上下文...",
            "🛠️ 准备调用合适的工具...",
            "⚙️ 规划执行步骤...",
        ]

        for i, step in enumerate(thinking_steps):
            yield StreamEvent(
                type=StreamEventType.THINKING_STEP,
                content=step,
                step_number=i + 1
            )
            # 模拟思考延迟
            await asyncio.sleep(0.5)

    async def _stream_response(
        self,
        response_text: str
    ) -> AsyncGenerator[StreamEvent, None]:
        """流式输出响应文本"""

        # 按句子或段落分割文本
        sentences = self._split_text(response_text)

        for sentence in sentences:
            yield StreamEvent(
                type=StreamEventType.RESPONSE_CHUNK,
                content=sentence.strip()
            )
            # 模拟打字效果
            await asyncio.sleep(0.1)

    def _split_text(self, text: str) -> List[str]:
        """分割文本为适合流式输出的块"""
        if not text:
            return []

        # 按句子分割
        sentences = re.split(r'[。！？\n]+', text)

        # 过滤空句子并合并短句子
        result = []
        current_chunk = ""

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            if len(current_chunk + sentence) < self.chunk_size:
                current_chunk += sentence + "。"
            else:
                if current_chunk:
                    result.append(current_chunk)
                current_chunk = sentence + "。"

        if current_chunk:
            result.append(current_chunk)

        return result

    def _extract_result_text(self, result: Any) -> str:
        """从 CrewAI 结果中提取文本"""
        try:
            # 尝试多种方式提取结果
            if hasattr(result, 'raw') and result.raw:
                return result.raw
            elif hasattr(result, 'tasks_output') and result.tasks_output:
                if isinstance(result.tasks_output, list) and len(result.tasks_output) > 0:
                    task_output = result.tasks_output[0]
                    if hasattr(task_output, 'output') and task_output.output:
                        return task_output.output
                    elif hasattr(task_output, 'raw') and task_output.raw:
                        return task_output.raw
                    else:
                        return str(task_output)
            elif hasattr(result, 'output') and result.output:
                return result.output
            else:
                return str(result)
        except Exception as e:
            logger.error(f"提取结果文本失败: {e}")
            return "抱歉，无法获取结果。"


class ToolCallMonitor:
    """工具调用监控器"""

    def __init__(self):
        self.tool_calls: List[Dict[str, Any]] = []
        self.current_tool: Optional[str] = None

    async def monitor_tool_call(
        self,
        tool_name: str,
        tool_func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """监控工具调用"""
        start_time = time.time()
        self.current_tool = tool_name

        try:
            logger.info(f"开始调用工具: {tool_name}")
            result = await tool_func(*args, **kwargs)

            duration = time.time() - start_time

            tool_call = {
                "tool_name": tool_name,
                "start_time": start_time,
                "end_time": time.time(),
                "duration": duration,
                "success": True,
                "result_summary": str(result)[:100] if result else ""
            }

            self.tool_calls.append(tool_call)
            logger.info(f"工具调用完成: {tool_name}, 耗时: {duration:.2f}s")

            return result

        except Exception as e:
            duration = time.time() - start_time

            tool_call = {
                "tool_name": tool_name,
                "start_time": start_time,
                "end_time": time.time(),
                "duration": duration,
                "success": False,
                "error": str(e)
            }

            self.tool_calls.append(tool_call)
            logger.error(f"工具调用失败: {tool_name}, 耗时: {duration:.2f}s, 错误: {e}")

            raise e

        finally:
            self.current_tool = None

    def get_tool_calls_summary(self) -> Dict[str, Any]:
        """获取工具调用摘要"""
        if not self.tool_calls:
            return {"total_calls": 0, "successful_calls": 0, "failed_calls": 0}

        successful_calls = sum(1 for call in self.tool_calls if call["success"])
        failed_calls = len(self.tool_calls) - successful_calls
        total_duration = sum(call["duration"] for call in self.tool_calls)

        return {
            "total_calls": len(self.tool_calls),
            "successful_calls": successful_calls,
            "failed_calls": failed_calls,
            "total_duration": total_duration,
            "average_duration": total_duration / len(self.tool_calls),
            "calls": self.tool_calls
        }


# 全局流式处理器实例
streaming_processor = StreamingAgentProcessor()
tool_monitor = ToolCallMonitor()


def get_streaming_processor() -> StreamingAgentProcessor:
    """获取全局流式处理器"""
    return streaming_processor


def get_tool_monitor() -> ToolCallMonitor:
    """获取全局工具监控器"""
    return tool_monitor


async def process_agent_with_streaming(
    agent: Agent,
    user_input: str,
    task_description: Optional[str] = None
) -> AsyncGenerator[StreamEvent, None]:
    """
    使用流式处理 Agent（便捷函数）

    Args:
        agent: CrewAI Agent 实例
        user_input: 用户输入
        task_description: 任务描述

    Yields:
        StreamEvent: 流式事件
    """
    async for event in streaming_processor.process_agent_streaming(
        agent, user_input, task_description
    ):
        yield event