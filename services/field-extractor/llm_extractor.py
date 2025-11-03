"""
LLM 字段提取器
使用 Qwen3-32B 从合同文本中提取字段
"""
import os
import sys
import logging
import httpx
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

# 尝试导入 common.config，如果失败则使用环境变量
try:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    from common.config import settings as common_settings
    USE_COMMON_CONFIG = True
except ImportError:
    USE_COMMON_CONFIG = False
    common_settings = None

logger = logging.getLogger(__name__)


@dataclass
class LLMExtractionResult:
    """LLM 提取结果"""
    field_name: str
    value: Any
    confidence: float
    reasoning: str  # LLM 的推理过程
    success: bool = True
    error_message: str = None


class PromptTemplate:
    """提示词模板"""
    
    # 字段提取提示词模板
    FIELD_EXTRACTION_TEMPLATE = """你是一个专业的合同分析助手。请从以下合同文本中提取指定的字段信息。

合同文本：
{contract_text}

需要提取的字段：
{field_description}

请按照以下格式返回JSON：
{{
    "value": "提取的值",
    "confidence": 0.95,
    "reasoning": "提取理由和依据"
}}

注意事项：
1. 如果找到明确的值，confidence 应该在 0.8-1.0 之间
2. 如果需要推理得出，confidence 应该在 0.5-0.8 之间
3. 如果无法确定，confidence 应该低于 0.5
4. reasoning 应该说明你是如何找到这个值的，引用原文片段
5. 只返回 JSON，不要包含其他解释文字
"""
    
    # 批量提取提示词模板
    BATCH_EXTRACTION_TEMPLATE = """你是一个专业的合同分析助手。请从以下合同文本中提取所有指定的字段信息。

合同文本：
{contract_text}

需要提取的字段列表：
{fields_description}

请按照以下格式返回JSON：
{{
    "field_name_1": {{
        "value": "提取的值",
        "confidence": 0.95,
        "reasoning": "提取理由"
    }},
    "field_name_2": {{
        "value": "提取的值",
        "confidence": 0.90,
        "reasoning": "提取理由"
    }}
}}

注意事项：
1. 每个字段都要尝试提取
2. 如果某个字段在文本中找不到，value 设为 null，confidence 设为 0
3. confidence 范围：明确值 0.8-1.0，推理值 0.5-0.8，不确定 <0.5
4. reasoning 要引用原文片段
5. 只返回 JSON，不要包含其他解释文字
"""
    
    # 分段提取提示词模板（用于长文本）
    SEGMENT_EXTRACTION_TEMPLATE = """你是一个专业的合同分析助手。请从以下合同片段中提取指定的字段信息。

合同片段（第 {segment_index}/{total_segments} 段）：
{segment_text}

需要提取的字段：
{field_description}

请按照以下格式返回JSON：
{{
    "value": "提取的值或null",
    "confidence": 0.95,
    "reasoning": "提取理由",
    "found": true
}}

注意：
1. 如果这个片段中没有相关信息，found 设为 false
2. 只返回 JSON，不要包含其他解释文字
"""


class LLMExtractor:
    """LLM 字段提取器"""
    
    def __init__(
        self,
        api_url: str = None,
        api_key: str = None,
        model: str = None,
        max_tokens: int = 30000
    ):
        """
        初始化 LLM 提取器
        
        参数:
        - api_url: API 地址
        - api_key: API 密钥
        - model: 模型名称
        - max_tokens: 最大 token 数
        """
        # 优先使用传入的参数，然后尝试从 common.config 读取，最后读取环境变量
        # 支持多种配置来源以保持兼容性
        if USE_COMMON_CONFIG and common_settings:
            # 从 common.config 读取（优先）
            _api_url = api_url or getattr(common_settings, "FIELD_EXTRACTOR_LLM_API_URL", None) or getattr(common_settings, "QWEN_LLM_API_URL", None)
            _api_key = api_key or getattr(common_settings, "FIELD_EXTRACTOR_LLM_API_KEY", None) or getattr(common_settings, "QWEN_LLM_API_KEY", None)
            _model = model or getattr(common_settings, "FIELD_EXTRACTOR_LLM_MODEL", None) or getattr(common_settings, "QWEN_LLM_MODEL", None)
        else:
            _api_url = None
            _api_key = None
            _model = None
        
        # 如果 common.config 中没有，则从环境变量读取
        self.api_url = api_url or _api_url or os.getenv("FIELD_EXTRACTOR_LLM_API_URL") or os.getenv("QWEN_LLM_API_URL", "https://api.siliconflow.cn/v1")
        self.api_key = api_key or _api_key or os.getenv("FIELD_EXTRACTOR_LLM_API_KEY") or os.getenv("QWEN_LLM_API_KEY")
        self.model = model or _model or os.getenv("FIELD_EXTRACTOR_LLM_MODEL") or os.getenv("QWEN_LLM_MODEL", "Qwen/Qwen2.5-32B-Instruct")
        self.max_tokens = max_tokens
        
        # 检查 API key
        if not self.api_key:
            logger.warning(
                "⚠️ LLM API key is not set! "
                "Please set FIELD_EXTRACTOR_LLM_API_KEY or QWEN_LLM_API_KEY environment variable. "
                "LLM extraction will fail with 401 Unauthorized error."
            )
        
        # 设置 HTTP 客户端
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            logger.error("LLM API key is missing! Authorization header will not be set.")
        
        self.client = httpx.AsyncClient(
            timeout=120.0,  # LLM 调用可能需要更长时间
            headers=headers
        )
        
        logger.info(f"Initialized LLM Extractor: {self.api_url}, model: {self.model}, api_key_set: {bool(self.api_key)}")
    
    async def close(self):
        """关闭客户端"""
        await self.client.aclose()
    
    async def extract_field(
        self,
        field_name: str,
        field_description: str,
        contract_text: str,
        context: Dict[str, Any] = None
    ) -> LLMExtractionResult:
        """
        使用 LLM 提取单个字段
        
        参数:
        - field_name: 字段名
        - field_description: 字段描述
        - contract_text: 合同文本
        - context: 额外上下文信息
        
        返回:
        - LLM 提取结果
        """
        try:
            # 构建提示词
            prompt = PromptTemplate.FIELD_EXTRACTION_TEMPLATE.format(
                contract_text=contract_text[:8000],  # 限制文本长度
                field_description=field_description
            )
            
            # 调用 LLM
            response_text = await self._call_llm(prompt)
            
            # 解析响应
            result_data = self._parse_json_response(response_text)
            
            if result_data:
                return LLMExtractionResult(
                    field_name=field_name,
                    value=result_data.get('value'),
                    confidence=float(result_data.get('confidence', 0.0)),
                    reasoning=result_data.get('reasoning', ''),
                    success=True
                )
            else:
                return LLMExtractionResult(
                    field_name=field_name,
                    value=None,
                    confidence=0.0,
                    reasoning='',
                    success=False,
                    error_message='Failed to parse LLM response'
                )
        
        except Exception as e:
            logger.error(f"Error extracting field {field_name}: {e}", exc_info=True)
            return LLMExtractionResult(
                field_name=field_name,
                value=None,
                confidence=0.0,
                reasoning='',
                success=False,
                error_message=str(e)
            )
    
    async def extract_fields_batch(
        self,
        fields: Dict[str, str],
        contract_text: str
    ) -> Dict[str, LLMExtractionResult]:
        """
        批量提取多个字段
        
        参数:
        - fields: 字段字典 {field_name: field_description}
        - contract_text: 合同文本
        
        返回:
        - 提取结果字典
        """
        try:
            # 构建字段描述
            fields_description = "\n".join([
                f"- {name}: {desc}"
                for name, desc in fields.items()
            ])
            
            # 构建提示词
            prompt = PromptTemplate.BATCH_EXTRACTION_TEMPLATE.format(
                contract_text=contract_text[:8000],
                fields_description=fields_description
            )
            
            # 调用 LLM
            response_text = await self._call_llm(prompt)
            
            # 解析响应
            results_data = self._parse_json_response(response_text)
            
            # 转换为结果对象
            results = {}
            for field_name in fields.keys():
                field_data = results_data.get(field_name, {})
                
                if isinstance(field_data, dict):
                    results[field_name] = LLMExtractionResult(
                        field_name=field_name,
                        value=field_data.get('value'),
                        confidence=float(field_data.get('confidence', 0.0)),
                        reasoning=field_data.get('reasoning', ''),
                        success=True
                    )
                else:
                    results[field_name] = LLMExtractionResult(
                        field_name=field_name,
                        value=None,
                        confidence=0.0,
                        reasoning='',
                        success=False,
                        error_message='Field not found in response'
                    )
            
            return results
        
        except Exception as e:
            logger.error(f"Error in batch extraction: {e}", exc_info=True)
            # 返回失败结果
            return {
                field_name: LLMExtractionResult(
                    field_name=field_name,
                    value=None,
                    confidence=0.0,
                    reasoning='',
                    success=False,
                    error_message=str(e)
                )
                for field_name in fields.keys()
            }
    
    async def extract_with_segments(
        self,
        field_name: str,
        field_description: str,
        segments: List[str]
    ) -> LLMExtractionResult:
        """
        分段提取（用于长文本）
        
        参数:
        - field_name: 字段名
        - field_description: 字段描述
        - segments: 文本片段列表
        
        返回:
        - LLM 提取结果
        """
        try:
            best_result = None
            best_confidence = 0.0
            
            total_segments = len(segments)
            
            for i, segment in enumerate(segments):
                # 构建提示词
                prompt = PromptTemplate.SEGMENT_EXTRACTION_TEMPLATE.format(
                    segment_index=i + 1,
                    total_segments=total_segments,
                    segment_text=segment[:4000],
                    field_description=field_description
                )
                
                # 调用 LLM
                response_text = await self._call_llm(prompt)
                
                # 解析响应
                result_data = self._parse_json_response(response_text)
                
                if result_data and result_data.get('found'):
                    confidence = float(result_data.get('confidence', 0.0))
                    
                    # 保留置信度最高的结果
                    if confidence > best_confidence:
                        best_confidence = confidence
                        best_result = result_data
            
            if best_result:
                return LLMExtractionResult(
                    field_name=field_name,
                    value=best_result.get('value'),
                    confidence=best_confidence,
                    reasoning=best_result.get('reasoning', ''),
                    success=True
                )
            else:
                return LLMExtractionResult(
                    field_name=field_name,
                    value=None,
                    confidence=0.0,
                    reasoning='Not found in any segment',
                    success=False
                )
        
        except Exception as e:
            logger.error(f"Error in segment extraction: {e}", exc_info=True)
            return LLMExtractionResult(
                field_name=field_name,
                value=None,
                confidence=0.0,
                reasoning='',
                success=False,
                error_message=str(e)
            )
    
    async def _call_llm(self, prompt: str) -> str:
        """
        调用 LLM API
        
        参数:
        - prompt: 提示词
        
        返回:
        - LLM 响应文本
        """
        try:
            request_data = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "你是一个专业的合同分析助手，擅长从合同文本中提取关键信息。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.1,  # 低温度，更确定性的输出
                "max_tokens": 2000,
                "response_format": {"type": "json_object"}  # 要求返回 JSON
            }
            
            logger.info(f"Calling LLM API: {self.api_url}/chat/completions")
            
            response = await self.client.post(
                f"{self.api_url}/chat/completions",
                json=request_data
            )
            
            response.raise_for_status()
            
            result = response.json()
            
            # 提取响应文本
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                return content
            else:
                raise ValueError("Invalid LLM response format")
        
        except Exception as e:
            logger.error(f"LLM API call failed: {e}", exc_info=True)
            raise
    
    def _parse_json_response(self, response_text: str) -> Optional[Dict[str, Any]]:
        """
        解析 JSON 响应
        
        参数:
        - response_text: 响应文本
        
        返回:
        - 解析后的字典
        """
        try:
            # 尝试直接解析
            return json.loads(response_text)
        except json.JSONDecodeError:
            # 尝试提取 JSON 部分
            try:
                # 查找 JSON 代码块
                if "```json" in response_text:
                    start = response_text.find("```json") + 7
                    end = response_text.find("```", start)
                    json_text = response_text[start:end].strip()
                    return json.loads(json_text)
                elif "```" in response_text:
                    start = response_text.find("```") + 3
                    end = response_text.find("```", start)
                    json_text = response_text[start:end].strip()
                    return json.loads(json_text)
                else:
                    # 尝试查找 JSON 对象
                    start = response_text.find("{")
                    end = response_text.rfind("}") + 1
                    if start != -1 and end > start:
                        json_text = response_text[start:end]
                        return json.loads(json_text)
            except Exception as e:
                logger.warning(f"Failed to extract JSON from response: {e}")
            
            return None


# 全局 LLM 提取器实例
_llm_extractor: Optional[LLMExtractor] = None


def get_llm_extractor() -> LLMExtractor:
    """获取全局 LLM 提取器实例"""
    global _llm_extractor
    if _llm_extractor is None:
        _llm_extractor = LLMExtractor()
    return _llm_extractor


async def close_llm_extractor():
    """关闭全局 LLM 提取器"""
    global _llm_extractor
    if _llm_extractor is not None:
        await _llm_extractor.close()
        _llm_extractor = None
