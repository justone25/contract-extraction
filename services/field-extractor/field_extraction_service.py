"""
字段提取服务主流程
整合模板匹配、LLM 提取、向量检索和数值标准化
"""
import asyncio
import logging
import sys
import os
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 添加 common 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../common'))

from template_matcher import TemplateMatcher, ExtractionResult as TemplateExtractionResult
from value_normalizer import ValueNormalizer
from llm_extractor import LLMExtractor, LLMExtractionResult

# 可选导入：向量检索（需要 pymilvus）
try:
    from semantic_retriever import SemanticRetriever, VectorSearchResult
    VECTOR_SEARCH_AVAILABLE = True
except ImportError:
    logger.warning("Vector search not available (pymilvus not installed)")
    SemanticRetriever = None
    VectorSearchResult = None
    VECTOR_SEARCH_AVAILABLE = False


class ExtractionMethod(str, Enum):
    """提取方法枚举"""
    TEMPLATE = "template"
    LLM = "llm"
    HYBRID = "hybrid"
    VECTOR_TEMPLATE = "vector_template"
    VECTOR_LLM = "vector_llm"


class ConfidenceLevel(str, Enum):
    """置信度级别"""
    HIGH = "high"  # >= 0.9
    MEDIUM = "medium"  # 0.7 - 0.9
    LOW = "low"  # < 0.7


@dataclass
class FieldExtractionRequest:
    """字段提取请求"""
    document_id: str  # 文档 ID
    field_name: str  # 字段名称
    field_description: str  # 字段描述
    field_type: str  # 字段类型（amount, date, rate, string, etc.）
    extraction_method: Optional[str] = "auto"  # 提取方法（auto, template, llm）
    section_hint: Optional[str] = None  # 章节提示
    patterns: Optional[List[str]] = None  # 正则模式（用于模板匹配）
    use_vector_search: bool = True  # 是否使用向量检索


@dataclass
class FieldExtractionResult:
    """字段提取结果"""
    field_name: str  # 字段名称
    raw_text: Optional[str]  # 原始文本
    standardized_value: Any  # 标准化值
    confidence: float  # 置信度（0-1）
    confidence_level: ConfidenceLevel  # 置信度级别
    needs_confirmation: bool  # 是否需要人工确认
    extraction_method: ExtractionMethod  # 实际使用的提取方法
    source_location: Optional[Dict[str, Any]]  # 来源位置
    reasoning: Optional[str]  # 推理过程（LLM）
    success: bool  # 是否成功
    error_message: Optional[str] = None  # 错误信息


class FieldExtractionService:
    """字段提取服务"""
    
    def __init__(
        self,
        template_matcher: TemplateMatcher = None,
        value_normalizer: ValueNormalizer = None,
        llm_extractor: LLMExtractor = None,
        semantic_retriever: SemanticRetriever = None
    ):
        """
        初始化字段提取服务
        
        参数:
        - template_matcher: 模板匹配器
        - value_normalizer: 数值标准化器
        - llm_extractor: LLM 提取器
        - semantic_retriever: 语义检索器
        """
        self.template_matcher = template_matcher or TemplateMatcher()
        self.value_normalizer = value_normalizer or ValueNormalizer()
        self.llm_extractor = llm_extractor or LLMExtractor()
        
        # 向量检索是可选的
        if semantic_retriever is not None:
            self.semantic_retriever = semantic_retriever
        elif VECTOR_SEARCH_AVAILABLE and SemanticRetriever is not None:
            self.semantic_retriever = SemanticRetriever()
        else:
            self.semantic_retriever = None
            logger.warning("Semantic retriever not available")
        
        # 置信度阈值
        self.high_confidence_threshold = 0.9
        self.medium_confidence_threshold = 0.7
        self.llm_min_confidence = 0.65  # 低于该置信度的 LLM 结果视为不可用
        
        logger.info("Initialized FieldExtractionService")
    
    def _clean_invalid_html_tags(self, text: str) -> str:
        """
        清理文本中的无效 HTML 标签
        
        策略：
        1. 检测文本是否已经是 Markdown（没有 HTML 标签），如果是则只做最小清理
        2. 如果包含 HTML 标签，先转换为 Markdown，然后清理
        3. 对已清理的 Markdown 文本采用保守处理，避免破坏格式
        
        参数:
        - text: 原始文本（可能是 Markdown 或包含 HTML）
        
        返回:
        - 清理后的文本（Markdown 格式）
        """
        if not text:
            return text
        
        # 检测文本中是否包含 HTML 标签
        has_html_tags = bool(re.search(r'<[a-z][^>]*>', text, flags=re.IGNORECASE))
        
        if has_html_tags:
            # 如果包含 HTML 标签，进行完整清理
            # 步骤1: 尝试将有效的 HTML 表格转换为 Markdown 表格
            text = self._convert_html_tables_to_markdown(text)
            
            # 步骤2: 移除空的 HTML 标签
            text = re.sub(r'<td\s*></td>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<th\s*></th>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<tr\s*></tr>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<td\s*/>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<th\s*/>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<tr\s*/>', '', text, flags=re.IGNORECASE)
            
            # 移除只包含空白字符的标签
            text = re.sub(r'<td\s*>[\s]*</td>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<th\s*>[\s]*</th>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<tr\s*>[\s]*</tr>', '', text, flags=re.IGNORECASE)
            
            # 移除其他常见的空标签
            text = re.sub(r'<div\s*></div>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<span\s*></span>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<div\s*/>', '', text, flags=re.IGNORECASE)
            text = re.sub(r'<span\s*/>', '', text, flags=re.IGNORECASE)
            
            # 步骤3: 提取有内容的 HTML 标签内的文本（但移除标签本身）
            text = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(r'<div[^>]*>(.*?)</div>', r'\1\n', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(r'<span[^>]*>(.*?)</span>', r'\1', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(r'<b[^>]*>(.*?)</b>', r'**\1**', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', text, flags=re.IGNORECASE | re.DOTALL)
            text = re.sub(r'<i[^>]*>(.*?)</i>', r'*\1*', text, flags=re.IGNORECASE | re.DOTALL)
        
        # 步骤4: 保守地清理多余的空白字符（避免破坏 Markdown 格式）
        # 对于已经是 Markdown 的文本，只清理明显的多余空白，不破坏表格格式
        
        # 保护 Markdown 表格行（以 | 开头的行）
        lines = text.split('\n')
        cleaned_lines = []
        for line in lines:
            # 如果是 Markdown 表格行，保持原样
            if re.match(r'^\s*\|', line):
                cleaned_lines.append(line)
            else:
                # 对于非表格行，清理多余的空白字符
                cleaned_line = re.sub(r'[ \t]+', ' ', line)  # 多个空格/制表符替换为单个空格
                cleaned_line = cleaned_line.strip()  # 清理首尾空白
                cleaned_lines.append(cleaned_line)
        
        text = '\n'.join(cleaned_lines)
        
        # 清理多个连续的空行（但保留表格之间的空行）
        text = re.sub(r'\n{4,}', '\n\n\n', text)  # 最多保留3个连续换行
        
        # 清理开头和结尾的空白
        text = text.strip()
        
        return text
    
    def _convert_html_tables_to_markdown(self, text: str) -> str:
        """
        将 HTML 表格转换为 Markdown 表格格式
        
        参数:
        - text: 包含 HTML 表格的文本
        
        返回:
        - 转换后的文本（HTML 表格已转换为 Markdown）
        """
        def convert_table(match):
            table_html = match.group(0)
            
            # 提取表头（<th>）
            headers = re.findall(r'<th[^>]*>(.*?)</th>', table_html, flags=re.IGNORECASE | re.DOTALL)
            # 提取数据行（<tr> 中的 <td>）
            rows = []
            for tr_match in re.finditer(r'<tr[^>]*>(.*?)</tr>', table_html, flags=re.IGNORECASE | re.DOTALL):
                tr_content = tr_match.group(1)
                cells = re.findall(r'<td[^>]*>(.*?)</td>', tr_content, flags=re.IGNORECASE | re.DOTALL)
                if cells:
                    rows.append(cells)
            
            # 如果找到有效的表格结构，转换为 Markdown
            if headers or rows:
                markdown_lines = []
                
                # 如果有表头，添加表头行
                if headers:
                    cleaned_headers = [self._clean_html_tag_content(h) for h in headers]
                    markdown_lines.append('| ' + ' | '.join(cleaned_headers) + ' |')
                    markdown_lines.append('| ' + ' | '.join(['---'] * len(cleaned_headers)) + ' |')
                
                # 添加数据行
                for row in rows:
                    cleaned_cells = [self._clean_html_tag_content(cell) for cell in row]
                    # 确保列数一致（如果表头存在）
                    if headers and len(cleaned_cells) != len(headers):
                        if len(cleaned_cells) < len(headers):
                            cleaned_cells.extend([''] * (len(headers) - len(cleaned_cells)))
                        else:
                            cleaned_cells = cleaned_cells[:len(headers)]
                    markdown_lines.append('| ' + ' | '.join(cleaned_cells) + ' |')
                
                return '\n'.join(markdown_lines) + '\n'
            
            return ''
        
        # 匹配并转换表格
        text = re.sub(r'<table[^>]*>.*?</table>', convert_table, text, flags=re.IGNORECASE | re.DOTALL)
        
        return text
    
    def _clean_html_tag_content(self, content: str) -> str:
        """
        清理 HTML 标签内容中的标签，只保留文本
        
        参数:
        - content: HTML 标签内容
        
        返回:
        - 清理后的纯文本
        """
        if not content:
            return ''
        
        # 移除所有 HTML 标签，只保留文本
        cleaned = re.sub(r'<[^>]+>', '', content)
        # 清理空白字符
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        # 解码 HTML 实体
        cleaned = cleaned.replace('&nbsp;', ' ')
        cleaned = cleaned.replace('&lt;', '<')
        cleaned = cleaned.replace('&gt;', '>')
        cleaned = cleaned.replace('&amp;', '&')
        
        return cleaned
    
    async def extract_field(
        self,
        request: FieldExtractionRequest,
        contract_text: str
    ) -> FieldExtractionResult:
        """
        提取单个字段
        
        参数:
        - request: 提取请求
        - contract_text: 合同文本
        
        返回:
        - 提取结果
        """
        try:
            # 清理文本中的无效 HTML 标签
            contract_text = self._clean_invalid_html_tags(contract_text)
            
            logger.info(f"Extracting field: {request.field_name} (method: {request.extraction_method})")
            
            # 决定提取策略
            if request.extraction_method == "auto":
                return await self._auto_extract(request, contract_text)
            elif request.extraction_method == "template":
                return await self._template_extract(request, contract_text)
            elif request.extraction_method == "llm":
                return await self._llm_extract(request, contract_text)
            else:
                return await self._auto_extract(request, contract_text)
                
        except Exception as e:
            logger.error(f"Error extracting field {request.field_name}: {e}", exc_info=True)
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=None,
                standardized_value=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.LOW,
                needs_confirmation=True,
                extraction_method=ExtractionMethod.TEMPLATE,
                source_location=None,
                reasoning=None,
                success=False,
                error_message=str(e)
            )
    
    async def _auto_extract(
        self,
        request: FieldExtractionRequest,
        contract_text: str
    ) -> FieldExtractionResult:
        """
        自动选择提取策略
        策略：模板优先 -> 向量检索 + 模板 -> LLM 辅助
        """
        logger.info(f"Auto extracting field: {request.field_name}")
        
        # 策略 1: 直接模板匹配（如果提供了模式）
        if request.patterns:
            logger.debug("Trying template matching with provided patterns")
            result = await self._template_extract(request, contract_text)
            if result.success and result.confidence >= self.medium_confidence_threshold:
                logger.info(f"Template matching succeeded with confidence {result.confidence:.2f}")
                return result
        
        # 策略 2: 向量检索 + 模板匹配（如果可用）
        if request.use_vector_search and self.semantic_retriever:
            logger.debug("Trying vector search + template matching")
            result = await self._vector_template_extract(request, contract_text)
            if result.success and result.confidence >= self.medium_confidence_threshold:
                logger.info(f"Vector + template succeeded with confidence {result.confidence:.2f}")
                return result
        
        # 策略 3: 向量检索 + LLM 提取（如果可用）
        if request.use_vector_search and self.semantic_retriever:
            logger.debug("Trying vector search + LLM extraction")
            result = await self._vector_llm_extract(request, contract_text)
            if result.success:
                logger.info(f"Vector + LLM succeeded with confidence {result.confidence:.2f}")
                return result
        
        # 策略 4: 直接 LLM 提取（降级）
        logger.debug("Falling back to direct LLM extraction")
        result = await self._llm_extract(request, contract_text)
        logger.info(f"Direct LLM extraction completed with confidence {result.confidence:.2f}")
        return result
    
    async def _template_extract(
        self,
        request: FieldExtractionRequest,
        contract_text: str
    ) -> FieldExtractionResult:
        """使用模板匹配提取"""
        try:
            # 导入 FieldSchema 和 ExtractionMethod
            from template_matcher import FieldSchema, ExtractionMethod as TMExtractionMethod
            
            # 创建 FieldSchema 对象
            schema = FieldSchema(
                name=request.field_name,
                description=request.field_description,
                field_type=request.field_type,
                extraction_method=TMExtractionMethod.REGEX,
                patterns=request.patterns or [],
                section_keywords=[request.section_hint] if request.section_hint else []
            )
            
            # 使用模板匹配
            match_result = self.template_matcher.extract_field(
                schema=schema,
                text=contract_text,
                sections=None
            )
            
            if not match_result.success or not match_result.value:
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.TEMPLATE,
                    source_location=None,
                    reasoning="Template matching failed",
                    success=False
                )
            
            # 标准化值
            standardized_value = self._normalize_value(
                value=match_result.value,
                field_type=request.field_type
            )
            
            # 评估置信度
            confidence = match_result.confidence
            confidence_level = self._get_confidence_level(confidence)
            needs_confirmation = confidence < self.high_confidence_threshold
            
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=match_result.raw_text,  # 正确的属性名
                standardized_value=standardized_value,
                confidence=confidence,
                confidence_level=confidence_level,
                needs_confirmation=needs_confirmation,
                extraction_method=ExtractionMethod.TEMPLATE,
                source_location=match_result.source_location if hasattr(match_result, 'source_location') else None,
                reasoning=f"Matched with pattern: {match_result.method.value if hasattr(match_result, 'method') else 'template'}",
                success=True
            )
            
        except Exception as e:
            logger.error(f"Template extraction error: {e}", exc_info=True)
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=None,
                standardized_value=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.LOW,
                needs_confirmation=True,
                extraction_method=ExtractionMethod.TEMPLATE,
                source_location=None,
                reasoning=None,
                success=False,
                error_message=str(e)
            )
    
    async def _llm_extract(
        self,
        request: FieldExtractionRequest,
        contract_text: str
    ) -> FieldExtractionResult:
        """使用 LLM 提取"""
        try:
            # 如果文本为空或几乎没有内容，直接返回失败，避免 LLM 幻觉
            if not contract_text or not contract_text.strip():
                logger.warning(f"LLM extraction skipped for {request.field_name}: empty contract text")
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.LLM,
                    source_location=None,
                    reasoning="Contract text empty, extraction skipped",
                    success=False,
                    error_message="empty_contract_text"
                )
            
            # 限制文本长度
            text_to_extract = contract_text[:4000]
            
            # 使用 LLM 提取（正确的方法名是 extract_field）
            llm_result = await self.llm_extractor.extract_field(
                field_name=request.field_name,
                field_description=request.field_description,
                contract_text=text_to_extract
            )
            
            value_is_empty = (
                llm_result.value is None or
                (isinstance(llm_result.value, str) and not llm_result.value.strip())
            )
            reasoning_is_missing = not llm_result.reasoning or not llm_result.reasoning.strip()
            if (
                not llm_result.success
                or value_is_empty
                or reasoning_is_missing
                or llm_result.confidence < self.llm_min_confidence
            ):
                logger.warning(
                    "Discarding LLM extraction for %s: success=%s, value=%s, confidence=%.2f",
                    request.field_name,
                    llm_result.success,
                    llm_result.value,
                    llm_result.confidence if llm_result.confidence is not None else -1.0,
                )
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.LLM,
                    source_location=None,
                    reasoning=llm_result.reasoning,
                    success=False,
                    error_message=llm_result.error_message or "low_confidence_or_empty_value"
                )
            
            # 标准化值
            standardized_value = self._normalize_value(
                value=llm_result.value,
                field_type=request.field_type
            )
            
            # 评估置信度
            confidence = llm_result.confidence
            confidence_level = self._get_confidence_level(confidence)
            needs_confirmation = confidence < self.high_confidence_threshold
            
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=str(llm_result.value),
                standardized_value=standardized_value,
                confidence=confidence,
                confidence_level=confidence_level,
                needs_confirmation=needs_confirmation,
                extraction_method=ExtractionMethod.LLM,
                source_location=None,
                reasoning=llm_result.reasoning,
                success=True
            )
            
        except Exception as e:
            logger.error(f"LLM extraction error: {e}", exc_info=True)
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=None,
                standardized_value=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.LOW,
                needs_confirmation=True,
                extraction_method=ExtractionMethod.LLM,
                source_location=None,
                reasoning=None,
                success=False,
                error_message=str(e)
            )
    
    async def _vector_template_extract(
        self,
        request: FieldExtractionRequest,
        contract_text: str
    ) -> FieldExtractionResult:
        """使用向量检索 + 模板匹配提取"""
        try:
            # 1. 向量检索相关章节
            search_results = await self.semantic_retriever.search_by_field_name(
                field_name=request.field_name,
                field_description=request.field_description,
                document_id=request.document_id,
                top_k=2
            )
            
            if not search_results:
                logger.warning(f"No relevant sections found for {request.field_name}")
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.VECTOR_TEMPLATE,
                    source_location=None,
                    reasoning="No relevant sections found",
                    success=False
                )
            
            # 2. 在检索到的章节中使用模板匹配
            from template_matcher import FieldSchema, ExtractionMethod as TMExtractionMethod
            
            best_result = None
            best_confidence = 0.0
            
            # 创建 FieldSchema
            schema = FieldSchema(
                name=request.field_name,
                description=request.field_description,
                field_type=request.field_type,
                extraction_method=TMExtractionMethod.REGEX,
                patterns=request.patterns or []
            )
            
            for search_result in search_results:
                match_result = self.template_matcher.extract_field(
                    schema=schema,
                    text=search_result.content,
                    sections=None
                )
                
                if match_result.success and match_result.confidence > best_confidence:
                    best_result = match_result
                    best_confidence = match_result.confidence
                    # 添加位置信息
                    best_result.location = {
                        "section_id": search_result.section_id,
                        "page_number": search_result.page_number,
                        "similarity_score": search_result.score
                    }
            
            if not best_result or not best_result.success:
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.VECTOR_TEMPLATE,
                    source_location=None,
                    reasoning="Template matching failed in retrieved sections",
                    success=False
                )
            
            # 3. 标准化值
            standardized_value = self._normalize_value(
                value=best_result.value,
                field_type=request.field_type
            )
            
            # 4. 评估置信度（结合向量检索分数）
            vector_score = search_results[0].score
            template_confidence = best_result.confidence
            combined_confidence = (vector_score * 0.3 + template_confidence * 0.7)
            
            confidence_level = self._get_confidence_level(combined_confidence)
            needs_confirmation = combined_confidence < self.high_confidence_threshold
            
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=best_result.matched_text,
                standardized_value=standardized_value,
                confidence=combined_confidence,
                confidence_level=confidence_level,
                needs_confirmation=needs_confirmation,
                extraction_method=ExtractionMethod.VECTOR_TEMPLATE,
                source_location=best_result.location,
                reasoning=f"Found in section with similarity {vector_score:.2f}, matched with pattern",
                success=True
            )
            
        except Exception as e:
            logger.error(f"Vector + template extraction error: {e}", exc_info=True)
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=None,
                standardized_value=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.LOW,
                needs_confirmation=True,
                extraction_method=ExtractionMethod.VECTOR_TEMPLATE,
                source_location=None,
                reasoning=None,
                success=False,
                error_message=str(e)
            )
    
    async def _vector_llm_extract(
        self,
        request: FieldExtractionRequest,
        contract_text: str
    ) -> FieldExtractionResult:
        """使用向量检索 + LLM 提取"""
        try:
            # 1. 向量检索相关章节
            search_results = await self.semantic_retriever.search_by_field_name(
                field_name=request.field_name,
                field_description=request.field_description,
                document_id=request.document_id,
                top_k=3
            )
            
            if not search_results:
                logger.warning(f"No relevant sections found for {request.field_name}")
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.VECTOR_LLM,
                    source_location=None,
                    reasoning="No relevant sections found",
                    success=False
                )
            
            # 2. 组合相关章节文本
            relevant_text = "\n\n".join([
                f"[章节 {i+1}]\n{result.content}"
                for i, result in enumerate(search_results)
            ])
            
            # 3. 使用 LLM 提取
            llm_result = await self.llm_extractor.extract_field(
                field_name=request.field_name,
                field_description=request.field_description,
                contract_text=relevant_text
            )
            
            if not llm_result.success or llm_result.value is None:
                return FieldExtractionResult(
                    field_name=request.field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.VECTOR_LLM,
                    source_location=None,
                    reasoning=llm_result.reasoning,
                    success=False,
                    error_message=llm_result.error_message
                )
            
            # 4. 标准化值
            standardized_value = self._normalize_value(
                value=llm_result.value,
                field_type=request.field_type
            )
            
            # 5. 评估置信度（结合向量检索分数）
            vector_score = search_results[0].score
            llm_confidence = llm_result.confidence
            combined_confidence = (vector_score * 0.2 + llm_confidence * 0.8)
            
            confidence_level = self._get_confidence_level(combined_confidence)
            needs_confirmation = combined_confidence < self.high_confidence_threshold
            
            # 6. 位置信息
            source_location = {
                "section_id": search_results[0].section_id,
                "page_number": search_results[0].page_number,
                "similarity_score": vector_score
            }
            
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=str(llm_result.value),
                standardized_value=standardized_value,
                confidence=combined_confidence,
                confidence_level=confidence_level,
                needs_confirmation=needs_confirmation,
                extraction_method=ExtractionMethod.VECTOR_LLM,
                source_location=source_location,
                reasoning=f"Found in section with similarity {vector_score:.2f}. {llm_result.reasoning}",
                success=True
            )
            
        except Exception as e:
            logger.error(f"Vector + LLM extraction error: {e}", exc_info=True)
            return FieldExtractionResult(
                field_name=request.field_name,
                raw_text=None,
                standardized_value=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.LOW,
                needs_confirmation=True,
                extraction_method=ExtractionMethod.VECTOR_LLM,
                source_location=None,
                reasoning=None,
                success=False,
                error_message=str(e)
            )
    
    def _normalize_value(self, value: Any, field_type: str) -> Any:
        """标准化字段值"""
        try:
            if value is None:
                return None
            
            value_str = str(value)
            
            if field_type == "amount":
                # 尝试金额标准化
                amount, error = self.value_normalizer.normalize_amount(value_str)
                if amount is not None:
                    return {"amount_value": float(amount), "amount_currency": "CNY"}
                return value_str
            
            elif field_type == "date":
                date, error = self.value_normalizer.normalize_date(value_str)
                return date if date else value_str
            
            elif field_type == "rate":
                rate, error = self.value_normalizer.normalize_rate(value_str)
                return {"rate_value": float(rate) if rate else None, "rate_unit": "annual"} if rate is not None else value_str
            
            elif field_type == "term":
                term, error = self.value_normalizer.normalize_term(value_str)
                return term if term else value_str
            
            else:
                return value_str
                
        except Exception as e:
            logger.warning(f"Value normalization error: {e}")
            return value
    
    def _get_confidence_level(self, confidence: float) -> ConfidenceLevel:
        """获取置信度级别"""
        if confidence >= self.high_confidence_threshold:
            return ConfidenceLevel.HIGH
        elif confidence >= self.medium_confidence_threshold:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    async def extract_multiple_fields(
        self,
        requests: List[FieldExtractionRequest],
        contract_text: str
    ) -> List[FieldExtractionResult]:
        """
        批量提取多个字段
        
        参数:
        - requests: 提取请求列表
        - contract_text: 合同文本
        
        返回:
        - 提取结果列表
        """
        logger.info(f"Extracting {len(requests)} fields")
        
        # 并发提取
        tasks = [
            self.extract_field(request, contract_text)
            for request in requests
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error extracting field {requests[i].field_name}: {result}")
                final_results.append(FieldExtractionResult(
                    field_name=requests[i].field_name,
                    raw_text=None,
                    standardized_value=None,
                    confidence=0.0,
                    confidence_level=ConfidenceLevel.LOW,
                    needs_confirmation=True,
                    extraction_method=ExtractionMethod.TEMPLATE,
                    source_location=None,
                    reasoning=None,
                    success=False,
                    error_message=str(result)
                ))
            else:
                final_results.append(result)
        
        logger.info(f"Extracted {len(final_results)} fields, {sum(1 for r in final_results if r.success)} successful")
        
        return final_results
    
    async def close(self):
        """关闭资源"""
        try:
            await self.llm_extractor.close()
            if self.semantic_retriever:
                await self.semantic_retriever.close()
            logger.info("Closed FieldExtractionService")
        except Exception as e:
            logger.error(f"Error closing FieldExtractionService: {e}")


# 全局服务实例
_service: Optional[FieldExtractionService] = None


def get_field_extraction_service() -> FieldExtractionService:
    """获取全局字段提取服务实例"""
    global _service
    if _service is None:
        _service = FieldExtractionService()
    return _service
