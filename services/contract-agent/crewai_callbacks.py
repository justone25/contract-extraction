"""
CrewAI 回调处理器
用于捕获 Agent 的思考过程和工具调用过程
"""
import logging
import json
import time
from typing import Any, Dict, List, Optional, Callable
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

logger = logging.getLogger(__name__)


class CrewAICallbackHandler(BaseCallbackHandler):
    """CrewAI 回调处理器，捕获思考和工具调用过程"""
    
    def __init__(self, on_thinking: Optional[Callable[[str], None]] = None,
                 on_tool_call: Optional[Callable[[str, Dict[str, Any], Any], None]] = None):
        """
        初始化回调处理器
        
        Args:
            on_thinking: 思考过程回调函数，接收思考文本
            on_tool_call: 工具调用回调函数，接收工具名、参数和结果
        """
        super().__init__()
        self.on_thinking = on_thinking
        self.on_tool_call = on_tool_call
        self.thinking_steps: List[str] = []
        self.tool_calls: List[Dict[str, Any]] = []
        self.current_thinking: str = ""
        self.llm_start_time: Optional[float] = None  # LLM调用开始时间
        
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> None:
        """LLM 开始调用"""
        self.llm_start_time = time.time()
        prompt_length = len(prompts[0]) if prompts else 0
        logger.info(f"[性能监控] LLM调用开始，prompt长度: {prompt_length}字符")
        # 可以记录 prompt 作为思考步骤的一部分
        if prompts:
            prompt_text = prompts[0][:200] if len(prompts[0]) > 200 else prompts[0]
            self.add_thinking(f"开始处理请求: {prompt_text}...")
        
    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        """LLM 调用结束"""
        llm_duration = None
        if self.llm_start_time:
            llm_duration = time.time() - self.llm_start_time
            self.llm_start_time = None
        
        token_info = ""
        if hasattr(response, 'llm_output') and response.llm_output:
            token_usage = response.llm_output.get('token_usage', {})
            if token_usage:
                token_info = f"，tokens: {token_usage.get('total_tokens', 'N/A')}"
        
        if llm_duration is not None:
            logger.info(f"[性能监控] LLM调用完成，耗时: {llm_duration:.2f}秒{token_info}")
        else:
            logger.info(f"[性能监控] LLM调用完成{token_info}")
        logger.debug(f"LLM ended, generations: {len(response.generations)}")
        # 尝试从响应中提取思考内容
        if response.generations and len(response.generations) > 0:
            for gen_list in response.generations:
                for gen in gen_list:
                    if hasattr(gen, 'text') and gen.text:
                        # 如果响应包含思考内容，添加为思考步骤
                        text = gen.text[:500]  # 限制长度
                        if len(text) > 50:  # 只添加有意义的文本
                            self.add_thinking(f"处理结果: {text}...")
        
    def on_llm_new_token(self, token: str, **kwargs: Any) -> None:
        """LLM 生成新 token"""
        # 可以累积 token 来构建思考过程
        self.current_thinking += token
        # 定期保存完整的思考片段
        if len(self.current_thinking) > 200:
            self.add_thinking(self.current_thinking[:200])
            self.current_thinking = self.current_thinking[200:]
        
    def on_llm_error(self, error: Exception, **kwargs: Any) -> None:
        """LLM 调用错误"""
        logger.error(f"LLM error: {error}")
        
    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs: Any) -> None:
        """工具开始调用"""
        tool_name = serialized.get("name", "unknown")
        logger.info(f"Tool started: {tool_name} with input: {input_str[:100]}...")
        
        # 解析输入参数
        try:
            if isinstance(input_str, str):
                # 尝试解析 JSON 格式的输入
                try:
                    input_params = json.loads(input_str)
                except json.JSONDecodeError:
                    # 如果不是 JSON，使用原始字符串
                    input_params = {"input": input_str}
            else:
                input_params = input_str
        except Exception as e:
            logger.warning(f"Failed to parse tool input: {e}")
            input_params = {"input": str(input_str)}
        
        tool_call_info = {
            "tool_name": tool_name,
            "input": input_params,
            "status": "started"
        }
        
        self.tool_calls.append(tool_call_info)
        
        if self.on_tool_call:
            self.on_tool_call(tool_name, input_params, None)
            
    def on_tool_end(self, output: str, **kwargs: Any) -> None:
        """工具调用结束"""
        if self.tool_calls:
            last_call = self.tool_calls[-1]
            last_call["status"] = "completed"
            last_call["output"] = output
            
            logger.info(f"Tool ended: {last_call.get('tool_name', 'unknown')}")
            
            if self.on_tool_call:
                self.on_tool_call(
                    last_call.get("tool_name", "unknown"),
                    last_call.get("input", {}),
                    output
                )
                
    def on_tool_error(self, error: Exception, **kwargs: Any) -> None:
        """工具调用错误"""
        if self.tool_calls:
            last_call = self.tool_calls[-1]
            last_call["status"] = "error"
            last_call["error"] = str(error)
            
        logger.error(f"Tool error: {error}")
        
    def on_agent_action(self, action: Any, **kwargs: Any) -> None:
        """Agent 执行动作（工具调用）"""
        tool_name = action.tool if hasattr(action, 'tool') else "unknown"
        tool_input = action.tool_input if hasattr(action, 'tool_input') else {}
        
        logger.info(f"Agent action: {tool_name}")
        
    def on_agent_finish(self, finish: Any, **kwargs: Any) -> None:
        """Agent 完成"""
        logger.info("Agent finished")
        
    def add_thinking(self, thinking_text: str):
        """添加思考步骤"""
        self.thinking_steps.append(thinking_text)
        self.current_thinking += thinking_text
        
        if self.on_thinking:
            self.on_thinking(thinking_text)
            
    def get_thinking_steps(self) -> List[str]:
        """获取所有思考步骤"""
        return self.thinking_steps.copy()
        
    def get_tool_calls(self) -> List[Dict[str, Any]]:
        """获取所有工具调用"""
        return self.tool_calls.copy()
        
    def reset(self):
        """重置状态"""
        self.thinking_steps.clear()
        self.tool_calls.clear()
        self.current_thinking = ""
