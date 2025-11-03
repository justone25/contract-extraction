"""
智能上下文构建器
从对话历史中提取关键信息，构建结构化上下文供 Agent 使用
"""
import re
import logging
from typing import Dict, Any, List, Optional, Set
from collections import defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)


class ContextBuilder:
    """智能上下文构建器"""
    
    def __init__(self, max_history_messages: int = 10):
        """
        初始化上下文构建器
        
        Args:
            max_history_messages: 最多使用的历史消息数量
        """
        self.max_history_messages = max_history_messages
    
    def build_context(
        self,
        conversation_history: List[Dict[str, Any]],
        current_message: Dict[str, Any],
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        构建智能上下文
        
        Args:
            conversation_history: 对话历史
            current_message: 当前用户消息
            user_preferences: 用户偏好（可选）
            
        Returns:
            结构化上下文字典
        """
        # 提取最近的历史消息
        recent_history = conversation_history[-self.max_history_messages:] if conversation_history else []
        
        # 提取关键信息
        context = {
            "conversation_summary": self._extract_conversation_summary(recent_history),
            "entities": self._extract_entities(recent_history, current_message),
            "recent_actions": self._extract_recent_actions(recent_history),
            "user_intent_hints": self._extract_intent_hints(recent_history, current_message),
            "contextual_info": self._build_contextual_info(recent_history, current_message),
            "user_preferences": user_preferences or {}
        }
        
        return context
    
    def _extract_conversation_summary(self, history: List[Dict[str, Any]]) -> str:
        """提取对话摘要"""
        if not history:
            return "这是新的对话，用户刚刚开始使用系统。"
        
        summary_parts = []
        
        # 统计操作类型
        operations = defaultdict(int)
        documents_mentioned = []
        business_ids_mentioned = []
        
        for msg in history:
            content = msg.get("content", "").lower()
            role = msg.get("role", "")
            
            # 统计操作
            if "上传" in content or "upload" in content:
                operations["上传文档"] += 1
            if "提取" in content or "extract" in content:
                operations["提取字段"] += 1
            if "校验" in content or "validate" in content or "验证" in content:
                operations["规则校验"] += 1
            if "查询" in content or "query" in content:
                operations["查询信息"] += 1
            
            # 提取文档ID
            doc_ids = re.findall(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', content, re.IGNORECASE)
            documents_mentioned.extend(doc_ids)
            
            # 提取业务编号
            biz_ids = re.findall(r'业务编号[：:]*\s*([A-Z0-9_]+)', content, re.IGNORECASE)
            business_ids_mentioned.extend(biz_ids)
        
        # 构建摘要
        if operations:
            op_list = [f"{k}({v}次)" for k, v in operations.items()]
            summary_parts.append(f"用户进行了以下操作：{', '.join(op_list)}")
        
        if documents_mentioned:
            unique_docs = list(set(documents_mentioned))[-3:]  # 最近3个文档
            summary_parts.append(f"涉及的文档ID：{', '.join(unique_docs)}")
        
        if business_ids_mentioned:
            unique_biz = list(set(business_ids_mentioned))[-2:]  # 最近2个业务编号
            summary_parts.append(f"涉及的业务编号：{', '.join(unique_biz)}")
        
        return "；".join(summary_parts) if summary_parts else "用户正在进行对话交互。"
    
    def _extract_entities(self, history: List[Dict[str, Any]], current_message: Dict[str, Any]) -> Dict[str, List[str]]:
        """提取实体信息（文档ID、业务编号等）"""
        entities = {
            "document_ids": [],
            "business_ids": [],
            "field_names": [],
            "keywords": []
        }
        
        # 从历史消息和当前消息中提取
        all_messages = history + [current_message]
        
        for msg in all_messages:
            content = msg.get("content", "")
            
            # 提取文档ID
            doc_patterns = [
                r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)',
                r'document[_\s]*id[：:]*\s*([a-zA-Z0-9_-]+)',
                r'doc[_\s]*id[：:]*\s*([a-zA-Z0-9_-]+)',
            ]
            for pattern in doc_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                entities["document_ids"].extend(matches)
            
            # 提取业务编号
            biz_patterns = [
                r'业务编号[：:]*\s*([A-Z0-9_]+)',
                r'business[_\s]*id[：:]*\s*([A-Z0-9_]+)',
                r'BIZ\d+',
                r'TEST_DOC_\d+',
            ]
            for pattern in biz_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                entities["business_ids"].extend(matches)
            
            # 提取字段名（如果提到）
            field_keywords = ["借款人", "借款金额", "利率", "期限", "还款方式", "担保人"]
            for keyword in field_keywords:
                if keyword in content:
                    entities["field_names"].append(keyword)
        
        # 去重并保留最近的
        entities["document_ids"] = list(set(entities["document_ids"]))[-5:]
        entities["business_ids"] = list(set(entities["business_ids"]))[-3:]
        entities["field_names"] = list(set(entities["field_names"]))
        
        return entities
    
    def _extract_recent_actions(self, history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """提取最近的操作"""
        actions = []
        
        for msg in history[-5:]:  # 最近5条消息
            content = msg.get("content", "")
            role = msg.get("role", "")
            
            if role == "assistant":
                # 从助手回复中推断操作
                if "上传" in content or "upload" in content.lower():
                    actions.append({"type": "upload", "timestamp": msg.get("timestamp")})
                elif "提取" in content or "extract" in content.lower():
                    actions.append({"type": "extract", "timestamp": msg.get("timestamp")})
                elif "校验" in content or "validate" in content.lower():
                    actions.append({"type": "validate", "timestamp": msg.get("timestamp")})
        
        return actions
    
    def _extract_intent_hints(self, history: List[Dict[str, Any]], current_message: Dict[str, Any]) -> List[str]:
        """提取意图提示"""
        hints = []
        
        # 检查是否有未完成的操作
        last_assistant_msg = None
        for msg in reversed(history):
            if msg.get("role") == "assistant":
                last_assistant_msg = msg
                break
        
        if last_assistant_msg:
            content = last_assistant_msg.get("content", "")
            # 如果上次提到了文档但没有校验，提示可能需要校验
            if "文档" in content and "校验" not in content and "验证" not in content:
                hints.append("用户可能想要对文档进行规则校验")
        
        # 检查当前消息中的隐式意图
        current_content = current_message.get("content", "").lower()
        
        # 隐式文档引用
        if any(word in current_content for word in ["这个", "那个", "文档", "合同"]):
            if not re.search(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', current_message.get("content", ""), re.IGNORECASE):
                hints.append("用户可能在引用之前提到的文档，需要从上下文中找到对应的文档ID")
        
        # 询问意图
        if any(word in current_content for word in ["怎么样", "如何", "可以", "能否"]):
            hints.append("用户可能在询问操作方式或建议")
        
        return hints
    
    def _build_contextual_info(
        self,
        history: List[Dict[str, Any]],
        current_message: Dict[str, Any]
    ) -> Dict[str, Any]:
        """构建上下文信息"""
        info = {
            "is_new_conversation": len(history) == 0,
            "conversation_length": len(history),
            "last_document_id": None,
            "last_business_id": None,
            "has_uploaded_files": False
        }
        
        # 检查是否有上传的文件
        for msg in history + [current_message]:
            if msg.get("files"):
                info["has_uploaded_files"] = True
                # 从文件信息中提取文档ID和业务编号
                for file_info in msg.get("files", []):
                    if isinstance(file_info, dict):
                        doc_id = file_info.get("documentId") or file_info.get("document_id")
                        if doc_id:
                            info["last_document_id"] = doc_id
                        
                        doc_info = file_info.get("documentInfo") or {}
                        biz_id = doc_info.get("business_id")
                        if biz_id:
                            info["last_business_id"] = biz_id
            
            # 也从消息内容中提取
            content = msg.get("content", "")
            doc_match = re.search(r'文档[ID:：:]*\s*([a-zA-Z0-9_-]+)', content, re.IGNORECASE)
            if doc_match:
                info["last_document_id"] = doc_match.group(1)
            
            biz_match = re.search(r'业务编号[：:]*\s*([A-Z0-9_]+)', content, re.IGNORECASE)
            if biz_match:
                info["last_business_id"] = biz_match.group(1)
        
        return info
    
    def format_context_for_agent(self, context: Dict[str, Any]) -> str:
        """
        将上下文格式化为 Agent 可理解的文本
        
        Args:
            context: 上下文字典
            
        Returns:
            格式化的上下文文本
        """
        parts = []
        
        # 对话摘要
        if context.get("conversation_summary"):
            parts.append(f"📋 **对话上下文**：{context['conversation_summary']}")
        
        # 实体信息
        entities = context.get("entities", {})
        if entities.get("document_ids"):
            parts.append(f"📄 **最近提到的文档ID**：{', '.join(entities['document_ids'])}")
        if entities.get("business_ids"):
            parts.append(f"💼 **最近提到的业务编号**：{', '.join(entities['business_ids'])}")
        
        # 上下文信息
        contextual_info = context.get("contextual_info", {})
        if contextual_info.get("last_document_id"):
            parts.append(f"📎 **当前文档ID**：{contextual_info['last_document_id']}")
        if contextual_info.get("last_business_id"):
            parts.append(f"💼 **当前业务编号**：{contextual_info['last_business_id']}")
        
        # 意图提示
        intent_hints = context.get("user_intent_hints", [])
        if intent_hints:
            parts.append(f"💡 **意图提示**：{'; '.join(intent_hints)}")
        
        # 用户偏好
        preferences = context.get("user_preferences", {})
        if preferences.get("preferred_business_ids"):
            parts.append(f"⭐ **用户常用业务编号**：{', '.join(preferences['preferred_business_ids'][:3])}")
        
        return "\n\n".join(parts) if parts else ""


# 全局上下文构建器实例
context_builder = ContextBuilder(max_history_messages=10)




