"""
主动建议引擎
基于用户历史行为和当前上下文，生成智能建议
"""
import logging
from typing import Dict, Any, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class SuggestionType(Enum):
    """建议类型"""
    UPLOAD_DOCUMENT = "upload_document"  # 建议上传文档
    EXTRACT_FIELDS = "extract_fields"  # 建议提取字段
    VALIDATE_RULES = "validate_rules"  # 建议执行规则校验
    QUERY_INFO = "query_info"  # 建议查询信息
    CONTINUE_WORKFLOW = "continue_workflow"  # 建议继续工作流


class Suggestion:
    """建议对象"""
    def __init__(
        self,
        suggestion_type: SuggestionType,
        title: str,
        description: str,
        action_hint: str,
        priority: int = 0
    ):
        self.type = suggestion_type
        self.title = title
        self.description = description
        self.action_hint = action_hint
        self.priority = priority  # 0-10，数字越大优先级越高
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "type": self.type.value,
            "title": self.title,
            "description": self.description,
            "action_hint": self.action_hint,
            "priority": self.priority
        }


class SuggestionEngine:
    """主动建议引擎"""
    
    def __init__(self):
        """初始化建议引擎"""
        pass
    
    def generate_suggestions(
        self,
        context: Dict[str, Any],
        user_preferences: Optional[Dict[str, Any]] = None,
        intent_analysis: Optional[Dict[str, Any]] = None
    ) -> List[Suggestion]:
        """
        生成建议
        
        Args:
            context: 上下文信息
            user_preferences: 用户偏好（可选）
            intent_analysis: 意图分析结果（可选）
            
        Returns:
            建议列表
        """
        suggestions = []
        
        contextual_info = context.get("contextual_info", {})
        recent_actions = context.get("recent_actions", [])
        entities = context.get("entities", {})
        
        # 1. 基于工作流状态生成建议
        workflow_suggestions = self._generate_workflow_suggestions(
            contextual_info, recent_actions, entities
        )
        suggestions.extend(workflow_suggestions)
        
        # 2. 基于用户偏好生成建议
        if user_preferences:
            preference_suggestions = self._generate_preference_suggestions(
                user_preferences, contextual_info
            )
            suggestions.extend(preference_suggestions)
        
        # 3. 基于意图分析生成建议
        if intent_analysis:
            intent_suggestions = self._generate_intent_suggestions(
                intent_analysis, contextual_info
            )
            suggestions.extend(intent_suggestions)
        
        # 按优先级排序
        suggestions.sort(key=lambda s: s.priority, reverse=True)
        
        # 返回前3个最重要的建议
        return suggestions[:3]
    
    def _generate_workflow_suggestions(
        self,
        contextual_info: Dict[str, Any],
        recent_actions: List[Dict[str, Any]],
        entities: Dict[str, Any]
    ) -> List[Suggestion]:
        """基于工作流状态生成建议"""
        suggestions = []
        
        has_document = bool(contextual_info.get("last_document_id"))
        has_business_id = bool(contextual_info.get("last_business_id"))
        
        # 检查最近的操作
        has_uploaded = any(a.get("type") == "upload" for a in recent_actions)
        has_extracted = any(a.get("type") == "extract" for a in recent_actions)
        has_validated = any(a.get("type") == "validate" for a in recent_actions)
        
        # 建议1：如果有文档但未提取字段，建议提取
        if has_document and not has_extracted:
            suggestions.append(Suggestion(
                suggestion_type=SuggestionType.EXTRACT_FIELDS,
                title="💡 建议提取文档字段",
                description="您已经上传了文档，建议提取关键字段以便后续分析。",
                action_hint="我可以帮您提取文档中的关键字段，例如借款人、借款金额、利率等信息。",
                priority=8
            ))
        
        # 建议2：如果已提取字段但未校验，建议执行规则校验
        if has_extracted and has_business_id and not has_validated:
            suggestions.append(Suggestion(
                suggestion_type=SuggestionType.VALIDATE_RULES,
                title="✅ 建议执行规则校验",
                description="字段已提取完成，建议执行规则校验以确保合同合规性。",
                action_hint=f"我可以使用业务编号 {contextual_info.get('last_business_id')} 执行规则校验。",
                priority=9
            ))
        
        # 建议3：如果没有文档但有业务编号，建议上传文档
        if not has_document and has_business_id:
            suggestions.append(Suggestion(
                suggestion_type=SuggestionType.UPLOAD_DOCUMENT,
                title="📄 建议上传文档",
                description=f"您提到了业务编号 {contextual_info.get('last_business_id')}，建议上传相关文档进行分析。",
                action_hint="您可以上传借款合同、借款凭证等相关文档。",
                priority=7
            ))
        
        return suggestions
    
    def _generate_preference_suggestions(
        self,
        user_preferences: Dict[str, Any],
        contextual_info: Dict[str, Any]
    ) -> List[Suggestion]:
        """基于用户偏好生成建议"""
        suggestions = []
        
        # 如果用户常用某个业务编号，但在当前对话中未使用，可以提示
        preferred_biz_ids = user_preferences.get("preferred_business_ids", [])
        current_biz_id = contextual_info.get("last_business_id")
        
        if preferred_biz_ids and not current_biz_id:
            # 获取最常用的业务编号
            most_used_biz_id = preferred_biz_ids[0] if preferred_biz_ids else None
            if most_used_biz_id:
                suggestions.append(Suggestion(
                    suggestion_type=SuggestionType.CONTINUE_WORKFLOW,
                    title="⭐ 使用常用业务编号",
                    description=f"您经常使用业务编号 {most_used_biz_id}，是否需要使用它？",
                    action_hint=f"可以在消息中指定：业务编号: {most_used_biz_id}",
                    priority=5
                ))
        
        # 基于操作模式建议
        operation_patterns = user_preferences.get("operation_patterns", {})
        if operation_patterns:
            # 找出最常用的操作
            most_common_op = max(operation_patterns.items(), key=lambda x: x[1])
            op_name, count = most_common_op
            
            # 如果用户经常做某个操作，在当前上下文中可以建议
            if op_name == "extract" and contextual_info.get("last_document_id"):
                suggestions.append(Suggestion(
                    suggestion_type=SuggestionType.EXTRACT_FIELDS,
                    title="📊 基于您的使用习惯",
                    description=f"您经常进行字段提取操作（已执行 {count} 次），建议对当前文档也进行字段提取。",
                    action_hint="我可以立即为您提取文档字段。",
                    priority=6
                ))
        
        return suggestions
    
    def _generate_intent_suggestions(
        self,
        intent_analysis: Dict[str, Any],
        contextual_info: Dict[str, Any]
    ) -> List[Suggestion]:
        """基于意图分析生成建议"""
        suggestions = []
        
        primary_intent = intent_analysis.get("primary_intent")
        needs_context = intent_analysis.get("needs_context", False)
        
        # 如果检测到需要上下文，提供帮助
        if needs_context:
            has_doc = bool(contextual_info.get("last_document_id"))
            if has_doc:
                doc_id = contextual_info.get("last_document_id")
                suggestions.append(Suggestion(
                    suggestion_type=SuggestionType.QUERY_INFO,
                    title="🔍 需要更多信息",
                    description="我理解您想了解文档信息，我可以帮您查询文档详情。",
                    action_hint=f"我可以查询文档 {doc_id} 的详细信息。",
                    priority=4
                ))
        
        return suggestions
    
    def format_suggestions_for_agent(self, suggestions: List[Suggestion]) -> str:
        """
        将建议格式化为 Agent 可理解的文本
        
        Args:
            suggestions: 建议列表
            
        Returns:
            格式化的建议文本
        """
        if not suggestions:
            return ""
        
        parts = ["💡 **智能建议**："]
        
        for i, suggestion in enumerate(suggestions, 1):
            parts.append(
                f"{i}. **{suggestion.title}**\n"
                f"   {suggestion.description}\n"
                f"   {suggestion.action_hint}"
            )
        
        return "\n\n".join(parts)


# 全局建议引擎实例
suggestion_engine = SuggestionEngine()




