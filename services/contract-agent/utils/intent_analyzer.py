"""
意图分析器
识别用户的显式和隐式意图，帮助 Agent 更好地理解用户需求
"""
import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class IntentType(Enum):
    """意图类型"""
    UPLOAD_DOCUMENT = "upload_document"  # 上传文档
    EXTRACT_FIELDS = "extract_fields"  # 提取字段
    VALIDATE_RULES = "validate_rules"  # 规则校验
    QUERY_DOCUMENT = "query_document"  # 查询文档
    QUERY_RESULT = "query_result"  # 查询结果
    ASK_HELP = "ask_help"  # 寻求帮助
    REFERENCE_PREVIOUS = "reference_previous"  # 引用之前的对话
    UNKNOWN = "unknown"  # 未知意图


class IntentAnalyzer:
    """意图分析器"""
    
    # 意图关键词映射
    INTENT_KEYWORDS = {
        IntentType.UPLOAD_DOCUMENT: [
            "上传", "upload", "添加文档", "添加文件", "导入", "提交文档"
        ],
        IntentType.EXTRACT_FIELDS: [
            "提取", "extract", "解析字段", "获取字段", "字段提取", "识别字段"
        ],
        IntentType.VALIDATE_RULES: [
            "校验", "验证", "validate", "检查", "规则校验", "合规性检查", "规则验证"
        ],
        IntentType.QUERY_DOCUMENT: [
            "查询文档", "查看文档", "文档信息", "query document", "文档详情"
        ],
        IntentType.QUERY_RESULT: [
            "结果", "校验结果", "验证结果", "结果如何", "怎么样", "status", "result"
        ],
        IntentType.ASK_HELP: [
            "帮助", "help", "如何", "怎么", "能否", "可以", "怎么做", "如何操作"
        ],
        IntentType.REFERENCE_PREVIOUS: [
            "这个", "那个", "刚才", "之前", "上面", "刚才的", "之前的", "this", "that", "previous"
        ]
    }
    
    def __init__(self):
        """初始化意图分析器"""
        # 构建关键词到意图的映射
        self.keyword_to_intent = {}
        for intent, keywords in self.INTENT_KEYWORDS.items():
            for keyword in keywords:
                self.keyword_to_intent[keyword.lower()] = intent
    
    def analyze(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        分析用户意图
        
        Args:
            user_message: 用户消息
            conversation_history: 对话历史（可选）
            context: 上下文信息（可选）
            
        Returns:
            意图分析结果字典
        """
        user_message_lower = user_message.lower()
        
        # 1. 显式意图识别
        explicit_intents = self._detect_explicit_intents(user_message_lower)
        
        # 2. 隐式意图识别
        implicit_intents = self._detect_implicit_intents(
            user_message, user_message_lower, conversation_history, context
        )
        
        # 3. 优先级排序
        primary_intent = self._determine_primary_intent(explicit_intents, implicit_intents)
        
        # 4. 提取关键参数
        parameters = self._extract_parameters(user_message, context)
        
        return {
            "primary_intent": primary_intent.value if primary_intent else IntentType.UNKNOWN.value,
            "explicit_intents": [intent.value for intent in explicit_intents],
            "implicit_intents": [intent.value for intent in implicit_intents],
            "confidence": self._calculate_confidence(explicit_intents, implicit_intents),
            "parameters": parameters,
            "needs_context": self._needs_context(primary_intent, user_message)
        }
    
    def _detect_explicit_intents(self, message_lower: str) -> List[IntentType]:
        """检测显式意图"""
        detected_intents = []
        
        for keyword, intent in self.keyword_to_intent.items():
            if keyword in message_lower:
                if intent not in detected_intents:
                    detected_intents.append(intent)
        
        return detected_intents
    
    def _detect_implicit_intents(
        self,
        message: str,
        message_lower: str,
        history: Optional[List[Dict[str, Any]]],
        context: Optional[Dict[str, Any]]
    ) -> List[IntentType]:
        """检测隐式意图"""
        implicit_intents = []
        
        # 检查是否有文档引用
        if self._has_document_reference(message, message_lower, history):
            implicit_intents.append(IntentType.REFERENCE_PREVIOUS)
        
        # 检查上下文推断的意图
        if context:
            # 如果有文档但未提取字段，可能想提取字段
            if context.get("contextual_info", {}).get("last_document_id"):
                if "提取" not in message_lower and "extract" not in message_lower:
                    # 如果没有明确说要提取，但询问文档相关内容，可能是想提取
                    if any(word in message_lower for word in ["怎么样", "如何", "什么", "字段", "信息"]):
                        implicit_intents.append(IntentType.EXTRACT_FIELDS)
            
            # 如果有字段但未校验，可能想校验
            if context.get("recent_actions"):
                recent_actions = context["recent_actions"]
                has_extracted = any(a.get("type") == "extract" for a in recent_actions)
                has_validated = any(a.get("type") == "validate" for a in recent_actions)
                
                if has_extracted and not has_validated:
                    if any(word in message_lower for word in ["校验", "验证", "检查", "合规", "怎么样"]):
                        implicit_intents.append(IntentType.VALIDATE_RULES)
        
        return implicit_intents
    
    def _has_document_reference(
        self,
        message: str,
        message_lower: str,
        history: Optional[List[Dict[str, Any]]]
    ) -> bool:
        """检查是否有文档引用"""
        # 检查引用词
        reference_words = ["这个", "那个", "刚才", "之前", "上面", "这个文档", "那个文档"]
        has_reference_word = any(word in message for word in reference_words)
        
        # 检查是否有文档ID
        has_doc_id = bool(re.search(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', message, re.IGNORECASE))
        
        # 如果有关键词但没有明确文档ID，可能是隐式引用
        if has_reference_word and not has_doc_id:
            return True
        
        # 如果历史中有文档但当前消息中没有
        if history:
            recent_messages = [msg.get("content", "") for msg in history[-3:]]
            has_doc_in_history = any(
                re.search(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', msg, re.IGNORECASE)
                for msg in recent_messages
            )
            if has_doc_in_history and not has_doc_id:
                return True
        
        return False
    
    def _determine_primary_intent(
        self,
        explicit_intents: List[IntentType],
        implicit_intents: List[IntentType]
    ) -> Optional[IntentType]:
        """确定主要意图"""
        # 优先级：显式意图 > 隐式意图
        if explicit_intents:
            # 如果有多个显式意图，选择第一个（也可以实现更复杂的优先级逻辑）
            return explicit_intents[0]
        
        if implicit_intents:
            return implicit_intents[0]
        
        return None
    
    def _extract_parameters(
        self,
        message: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """提取关键参数"""
        parameters = {}
        
        # 提取文档ID
        doc_match = re.search(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', message, re.IGNORECASE)
        if doc_match:
            parameters["document_id"] = doc_match.group(1)
        elif context and context.get("contextual_info", {}).get("last_document_id"):
            parameters["document_id"] = context["contextual_info"]["last_document_id"]
        
        # 提取业务编号
        biz_match = re.search(r'业务编号[：:]*\s*([A-Z0-9_]+)', message, re.IGNORECASE)
        if biz_match:
            parameters["business_id"] = biz_match.group(1)
        elif context and context.get("contextual_info", {}).get("last_business_id"):
            parameters["business_id"] = context["contextual_info"]["last_business_id"]
        
        # 提取字段名（如果提到）
        field_keywords = ["借款人", "借款金额", "利率", "期限", "还款方式"]
        mentioned_fields = [field for field in field_keywords if field in message]
        if mentioned_fields:
            parameters["fields"] = mentioned_fields
        
        return parameters
    
    def _calculate_confidence(
        self,
        explicit_intents: List[IntentType],
        implicit_intents: List[IntentType]
    ) -> float:
        """计算意图识别的置信度"""
        if explicit_intents:
            return 0.9  # 显式意图置信度高
        elif implicit_intents:
            return 0.6  # 隐式意图置信度中等
        else:
            return 0.3  # 未知意图置信度低
    
    def _needs_context(self, intent: Optional[IntentType], message: str) -> bool:
        """判断是否需要上下文信息"""
        if not intent:
            return False
        
        # 引用之前的对话需要上下文
        if intent == IntentType.REFERENCE_PREVIOUS:
            return True
        
        # 如果消息中有引用词但没有明确ID，需要上下文
        reference_words = ["这个", "那个", "刚才", "之前"]
        if any(word in message for word in reference_words):
            if not re.search(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', message, re.IGNORECASE):
                return True
        
        return False


# 全局意图分析器实例
intent_analyzer = IntentAnalyzer()




