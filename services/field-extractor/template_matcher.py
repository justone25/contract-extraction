"""
模板匹配引擎
基于章节锚点定位和正则表达式提取字段
"""
import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ExtractionMethod(Enum):
    """提取方法"""
    REGEX = "regex"  # 正则表达式
    ANCHOR = "anchor"  # 锚点定位
    KEY_VALUE = "key_value"  # Key-Value 偏移
    SECTION = "section"  # 章节提取


@dataclass
class FieldSchema:
    """字段 Schema 定义"""
    name: str  # 字段名
    description: str  # 字段描述
    field_type: str  # 字段类型：string, number, date, amount, rate
    extraction_method: ExtractionMethod  # 提取方法
    patterns: List[str]  # 正则表达式模式列表
    section_keywords: List[str] = None  # 章节关键词
    key_patterns: List[str] = None  # Key 模式（用于 Key-Value 提取）
    required: bool = True  # 是否必需
    default_value: Any = None  # 默认值


@dataclass
class ExtractionResult:
    """提取结果"""
    field_name: str  # 字段名
    raw_text: str  # 原始文本
    value: Any  # 提取的值
    confidence: float  # 置信度 (0-1)
    method: ExtractionMethod  # 使用的提取方法
    source_location: Dict[str, Any]  # 原文位置信息
    success: bool = True  # 是否成功
    error_message: str = None  # 错误信息


class TemplateMatcher:
    """模板匹配引擎"""
    
    def __init__(self):
        """初始化匹配引擎"""
        self.field_schemas: Dict[str, FieldSchema] = {}
        self.contract_type_schemas: Dict[str, List[FieldSchema]] = {}
        self._load_default_schemas()
    
    def _load_default_schemas(self):
        """加载默认的字段 Schema"""
        # 借款合同字段 Schema
        loan_contract_schemas = [
            # 贷款金额
            FieldSchema(
                name="loan_amount",
                description="贷款金额",
                field_type="amount",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'贷款金额[为：:是]\s*人民币\s*([^元（）()]+)元',
                    r'借款金额[为：:是]\s*人民币\s*([^元（）()]+)元',
                    r'贷款金额[为：:是]\s*([^元（）()]+)元',
                    r'¥\s*([\d,]+(?:\.\d{2})?)',
                    r'RMB\s*([\d,]+(?:\.\d{2})?)',
                ],
                section_keywords=["贷款金额", "借款金额", "第一条"]
            ),
            
            # 贷款期限
            FieldSchema(
                name="loan_term",
                description="贷款期限",
                field_type="string",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'贷款期限[为：:是]\s*(\d+)\s*个?月',
                    r'借款期限[为：:是]\s*(\d+)\s*个?月',
                    r'期限[为：:是]\s*(\d+)\s*个?月',
                ],
                section_keywords=["贷款期限", "借款期限", "第二条"]
            ),
            
            # 起始日期
            FieldSchema(
                name="start_date",
                description="贷款起始日期",
                field_type="date",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'自\s*(\d{4}年\d{1,2}月\d{1,2}日)',
                    r'自\s*(\d{4}-\d{1,2}-\d{1,2})',
                    r'起始日[为：:是]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
                ],
                section_keywords=["贷款期限", "起始日"]
            ),
            
            # 到期日期
            FieldSchema(
                name="end_date",
                description="贷款到期日期",
                field_type="date",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'至\s*(\d{4}年\d{1,2}月\d{1,2}日)',
                    r'至\s*(\d{4}-\d{1,2}-\d{1,2})',
                    r'到期日[为：:是]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
                ],
                section_keywords=["贷款期限", "到期日"]
            ),
            
            # 贷款利率
            FieldSchema(
                name="interest_rate",
                description="贷款利率",
                field_type="rate",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'年利率[为：:是]\s*([\d.]+)%',
                    r'利率[为：:是]\s*([\d.]+)%',
                    r'贷款利率[为：:是]\s*([\d.]+)%',
                ],
                section_keywords=["贷款利率", "利率", "第三条"]
            ),
            
            # 还款方式
            FieldSchema(
                name="repayment_method",
                description="还款方式",
                field_type="string",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'还款方式[为：:是]\s*([^。\n]+)',
                    r'偿还方式[为：:是]\s*([^。\n]+)',
                ],
                section_keywords=["还款方式", "偿还方式", "第四条"]
            ),
            
            # 合同编号
            FieldSchema(
                name="contract_number",
                description="合同编号",
                field_type="string",
                extraction_method=ExtractionMethod.REGEX,
                patterns=[
                    r'合同编号[：:]\s*([A-Z0-9\-]+)',
                    r'编号[：:]\s*([A-Z0-9\-]+)',
                ],
                section_keywords=["合同编号", "编号"]
            ),
            
            # 借款人
            FieldSchema(
                name="borrower",
                description="借款人",
                field_type="string",
                extraction_method=ExtractionMethod.KEY_VALUE,
                patterns=[
                    r'借款人[：:]\s*([^\n（）()]+)',
                    r'甲方[：:]\s*([^\n（）()]+)',
                ],
                key_patterns=["借款人", "甲方"],
                section_keywords=["借款人", "甲方"]
            ),
            
            # 贷款人
            FieldSchema(
                name="lender",
                description="贷款人",
                field_type="string",
                extraction_method=ExtractionMethod.KEY_VALUE,
                patterns=[
                    r'贷款人[：:]\s*([^\n（）()]+)',
                    r'乙方[：:]\s*([^\n（）()]+)',
                ],
                key_patterns=["贷款人", "乙方"],
                section_keywords=["贷款人", "乙方"]
            ),
        ]
        
        self.contract_type_schemas["loan_contract"] = loan_contract_schemas
        
        # 注册所有字段
        for schema in loan_contract_schemas:
            self.field_schemas[schema.name] = schema
        
        logger.info(f"Loaded {len(loan_contract_schemas)} field schemas for loan_contract")
    
    def register_schema(self, schema: FieldSchema):
        """注册字段 Schema"""
        self.field_schemas[schema.name] = schema
        logger.info(f"Registered field schema: {schema.name}")
    
    def get_schemas_for_contract_type(self, contract_type: str) -> List[FieldSchema]:
        """获取指定合同类型的字段 Schema"""
        return self.contract_type_schemas.get(contract_type, [])
    
    def extract_field(
        self,
        schema: FieldSchema,
        text: str,
        sections: List[Dict[str, Any]] = None
    ) -> ExtractionResult:
        """
        提取单个字段
        
        参数:
        - schema: 字段 Schema
        - text: 合同文本
        - sections: 章节列表（可选）
        
        返回:
        - 提取结果
        """
        try:
            # 1. 如果有章节信息，先定位到相关章节
            search_text = text
            section_info = None
            
            if sections and schema.section_keywords:
                relevant_sections = self._find_relevant_sections(
                    sections,
                    schema.section_keywords
                )
                if relevant_sections:
                    # 使用最相关的章节
                    section = relevant_sections[0]
                    search_text = section.get('content', text)
                    section_info = {
                        'number': section.get('number'),
                        'title': section.get('title')
                    }
            
            # 2. 根据提取方法执行提取
            if schema.extraction_method == ExtractionMethod.REGEX:
                return self._extract_by_regex(schema, search_text, section_info)
            
            elif schema.extraction_method == ExtractionMethod.KEY_VALUE:
                return self._extract_by_key_value(schema, search_text, section_info)
            
            elif schema.extraction_method == ExtractionMethod.ANCHOR:
                return self._extract_by_anchor(schema, search_text, section_info)
            
            elif schema.extraction_method == ExtractionMethod.SECTION:
                return self._extract_by_section(schema, sections, section_info)
            
            else:
                return ExtractionResult(
                    field_name=schema.name,
                    raw_text="",
                    value=None,
                    confidence=0.0,
                    method=schema.extraction_method,
                    source_location={},
                    success=False,
                    error_message=f"Unsupported extraction method: {schema.extraction_method}"
                )
        
        except Exception as e:
            logger.error(f"Error extracting field {schema.name}: {e}", exc_info=True)
            return ExtractionResult(
                field_name=schema.name,
                raw_text="",
                value=None,
                confidence=0.0,
                method=schema.extraction_method,
                source_location={},
                success=False,
                error_message=str(e)
            )
    
    def _extract_by_regex(
        self,
        schema: FieldSchema,
        text: str,
        section_info: Dict[str, Any] = None
    ) -> ExtractionResult:
        """使用正则表达式提取"""
        for pattern in schema.patterns:
            try:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    raw_text = match.group(0)
                    value = match.group(1) if match.lastindex >= 1 else match.group(0)
                    
                    # 清理值
                    value = value.strip()
                    
                    # 计算置信度
                    confidence = 0.9  # 正则匹配的基础置信度
                    if section_info:
                        confidence = 0.95  # 如果在正确的章节中找到，置信度更高
                    
                    return ExtractionResult(
                        field_name=schema.name,
                        raw_text=raw_text,
                        value=value,
                        confidence=confidence,
                        method=ExtractionMethod.REGEX,
                        source_location={
                            'section': section_info,
                            'pattern': pattern
                        },
                        success=True
                    )
            except Exception as e:
                logger.warning(f"Pattern {pattern} failed: {e}")
                continue
        
        # 未找到匹配
        return ExtractionResult(
            field_name=schema.name,
            raw_text="",
            value=schema.default_value,
            confidence=0.0,
            method=ExtractionMethod.REGEX,
            source_location={},
            success=False,
            error_message="No pattern matched"
        )
    
    def _extract_by_key_value(
        self,
        schema: FieldSchema,
        text: str,
        section_info: Dict[str, Any] = None
    ) -> ExtractionResult:
        """使用 Key-Value 偏移提取"""
        # Key-Value 提取类似于正则，但更关注键值对结构
        return self._extract_by_regex(schema, text, section_info)
    
    def _extract_by_anchor(
        self,
        schema: FieldSchema,
        text: str,
        section_info: Dict[str, Any] = None
    ) -> ExtractionResult:
        """使用锚点定位提取"""
        # 锚点定位：找到关键词后，提取其后的内容
        if not schema.section_keywords:
            return ExtractionResult(
                field_name=schema.name,
                raw_text="",
                value=None,
                confidence=0.0,
                method=ExtractionMethod.ANCHOR,
                source_location={},
                success=False,
                error_message="No anchor keywords defined"
            )
        
        for keyword in schema.section_keywords:
            # 查找关键词位置
            pos = text.find(keyword)
            if pos != -1:
                # 提取关键词后的内容（到下一个换行或句号）
                after_text = text[pos + len(keyword):]
                match = re.search(r'[：:]\s*([^。\n]+)', after_text)
                if match:
                    value = match.group(1).strip()
                    return ExtractionResult(
                        field_name=schema.name,
                        raw_text=keyword + match.group(0),
                        value=value,
                        confidence=0.85,
                        method=ExtractionMethod.ANCHOR,
                        source_location={
                            'section': section_info,
                            'anchor': keyword
                        },
                        success=True
                    )
        
        return ExtractionResult(
            field_name=schema.name,
            raw_text="",
            value=None,
            confidence=0.0,
            method=ExtractionMethod.ANCHOR,
            source_location={},
            success=False,
            error_message="No anchor found"
        )
    
    def _extract_by_section(
        self,
        schema: FieldSchema,
        sections: List[Dict[str, Any]],
        section_info: Dict[str, Any] = None
    ) -> ExtractionResult:
        """提取整个章节内容"""
        if not sections or not schema.section_keywords:
            return ExtractionResult(
                field_name=schema.name,
                raw_text="",
                value=None,
                confidence=0.0,
                method=ExtractionMethod.SECTION,
                source_location={},
                success=False,
                error_message="No sections provided"
            )
        
        relevant_sections = self._find_relevant_sections(sections, schema.section_keywords)
        if relevant_sections:
            section = relevant_sections[0]
            content = section.get('content', '')
            
            return ExtractionResult(
                field_name=schema.name,
                raw_text=content,
                value=content,
                confidence=0.9,
                method=ExtractionMethod.SECTION,
                source_location={
                    'section': {
                        'number': section.get('number'),
                        'title': section.get('title')
                    }
                },
                success=True
            )
        
        return ExtractionResult(
            field_name=schema.name,
            raw_text="",
            value=None,
            confidence=0.0,
            method=ExtractionMethod.SECTION,
            source_location={},
            success=False,
            error_message="No relevant section found"
        )
    
    def _find_relevant_sections(
        self,
        sections: List[Dict[str, Any]],
        keywords: List[str]
    ) -> List[Dict[str, Any]]:
        """查找相关章节"""
        relevant = []
        
        for section in sections:
            title = section.get('title', '')
            content = section.get('content', '')
            
            # 检查标题或内容是否包含关键词
            for keyword in keywords:
                if keyword in title or keyword in content[:50]:
                    relevant.append(section)
                    break
        
        return relevant
    
    def extract_all_fields(
        self,
        contract_type: str,
        text: str,
        sections: List[Dict[str, Any]] = None
    ) -> Dict[str, ExtractionResult]:
        """
        提取所有字段
        
        参数:
        - contract_type: 合同类型
        - text: 合同文本
        - sections: 章节列表（可选）
        
        返回:
        - 字段提取结果字典
        """
        schemas = self.get_schemas_for_contract_type(contract_type)
        results = {}
        
        logger.info(f"Extracting {len(schemas)} fields for contract type: {contract_type}")
        
        for schema in schemas:
            result = self.extract_field(schema, text, sections)
            results[schema.name] = result
            
            if result.success:
                logger.info(f"✓ Extracted {schema.name}: {result.value} (confidence: {result.confidence:.2f})")
            else:
                logger.warning(f"✗ Failed to extract {schema.name}: {result.error_message}")
        
        return results
    
    def get_extraction_summary(
        self,
        results: Dict[str, ExtractionResult]
    ) -> Dict[str, Any]:
        """
        获取提取摘要
        
        参数:
        - results: 提取结果字典
        
        返回:
        - 摘要信息
        """
        total = len(results)
        successful = sum(1 for r in results.values() if r.success)
        failed = total - successful
        
        avg_confidence = sum(r.confidence for r in results.values()) / total if total > 0 else 0.0
        
        return {
            'total_fields': total,
            'successful': successful,
            'failed': failed,
            'success_rate': successful / total if total > 0 else 0.0,
            'average_confidence': avg_confidence,
            'failed_fields': [name for name, r in results.items() if not r.success]
        }
