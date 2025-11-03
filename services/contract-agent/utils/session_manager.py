"""
高性能会话管理器
使用 LRU 缓存防止内存泄漏
支持用户偏好记录和分析
"""
import time
import asyncio
import re
from typing import Dict, Any, Optional, List
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class UserPreferences:
    """用户偏好数据结构"""
    preferred_business_ids: List[str] = field(default_factory=list)  # 常用业务编号
    operation_patterns: Dict[str, int] = field(default_factory=dict)  # 操作模式统计
    document_types: List[str] = field(default_factory=list)  # 常用文档类型
    interaction_style: str = "balanced"  # 交互风格：detailed, concise, balanced
    last_updated: float = field(default_factory=time.time)


@dataclass
class Session:
    """会话数据结构"""
    messages: List[Dict[str, Any]]
    created_at: float
    last_accessed: float
    preferences: UserPreferences = field(default_factory=UserPreferences)

    def __post_init__(self):
        if self.last_accessed is None:
            self.last_accessed = time.time()


class LRUSessionManager:
    """LRU 缓存会话管理器"""

    def __init__(self, max_sessions: int = 1000, session_ttl: int = 3600):
        """
        初始化会话管理器

        Args:
            max_sessions: 最大会话数量
            session_ttl: 会话过期时间（秒）
        """
        self.max_sessions = max_sessions
        self.session_ttl = session_ttl
        self._sessions: OrderedDict[str, Session] = OrderedDict()
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False  # 初始化为 False，等待启动

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        获取会话数据

        Args:
            session_id: 会话ID

        Returns:
            会话数据，如果不存在返回 None
        """
        async with self._lock:
            if session_id in self._sessions:
                # 移动到末尾（最近使用）
                session = self._sessions[session_id]
                session.last_accessed = time.time()
                self._sessions.move_to_end(session_id)

                # 转换为原始格式
                return {
                    "messages": session.messages,
                    "created_at": session.created_at,
                    "preferences": {
                        "preferred_business_ids": session.preferences.preferred_business_ids,
                        "operation_patterns": session.preferences.operation_patterns,
                        "document_types": session.preferences.document_types,
                        "interaction_style": session.preferences.interaction_style
                    }
                }
            return None

    async def create_session(self, session_id: str) -> None:
        """
        创建新会话

        Args:
            session_id: 会话ID
        """
        async with self._lock:
            # 如果会话已存在，更新访问时间
            if session_id in self._sessions:
                self._sessions[session_id].last_accessed = time.time()
                self._sessions.move_to_end(session_id)
                return

            # 检查是否需要删除最旧的会话
            if len(self._sessions) >= self.max_sessions:
                oldest_key = next(iter(self._sessions))
                del self._sessions[oldest_key]
                logger.info(f"会话缓存已满，删除最旧会话: {oldest_key}")

            # 创建新会话
            current_time = time.time()
            self._sessions[session_id] = Session(
                messages=[],
                created_at=current_time,
                last_accessed=current_time,
                preferences=UserPreferences()
            )
            logger.debug(f"创建新会话: {session_id}")

    async def add_message(self, session_id: str, message: Dict[str, Any]) -> None:
        """
        向会话添加消息

        Args:
            session_id: 会话ID
            message: 消息内容
        """
        async with self._lock:
            if session_id not in self._sessions:
                await self.create_session(session_id)

            session = self._sessions[session_id]
            session.messages.append(message)
            session.last_accessed = time.time()
            self._sessions.move_to_end(session_id)
            
            # 更新用户偏好（基于用户消息）
            if message.get("role") == "user":
                self._update_preferences_from_message(session.preferences, message)

            # 限制消息数量，防止单个会话过大
            max_messages = 100
            if len(session.messages) > max_messages:
                session.messages = session.messages[-max_messages:]
                logger.warning(f"会话 {session_id} 消息过多，保留最近 {max_messages} 条")
    
    def _update_preferences_from_message(self, preferences: UserPreferences, message: Dict[str, Any]) -> None:
        """从消息中更新用户偏好"""
        content = message.get("content", "")
        
        # 提取业务编号
        biz_patterns = [
            r'业务编号[：:]*\s*([A-Z0-9_]+)',
            r'business[_\s]*id[：:]*\s*([A-Z0-9_]+)',
            r'BIZ\d+',
        ]
        for pattern in biz_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for biz_id in matches:
                if biz_id not in preferences.preferred_business_ids:
                    preferences.preferred_business_ids.append(biz_id)
                # 限制最多保存10个常用业务编号
                if len(preferences.preferred_business_ids) > 10:
                    preferences.preferred_business_ids = preferences.preferred_business_ids[-10:]
        
        # 统计操作模式
        content_lower = content.lower()
        if "上传" in content or "upload" in content_lower:
            preferences.operation_patterns["upload"] = preferences.operation_patterns.get("upload", 0) + 1
        if "提取" in content or "extract" in content_lower:
            preferences.operation_patterns["extract"] = preferences.operation_patterns.get("extract", 0) + 1
        if "校验" in content or "validate" in content_lower or "验证" in content_lower:
            preferences.operation_patterns["validate"] = preferences.operation_patterns.get("validate", 0) + 1
        
        # 更新最后更新时间
        preferences.last_updated = time.time()
    
    async def get_user_preferences(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        获取用户偏好
        
        Args:
            session_id: 会话ID
            
        Returns:
            用户偏好字典，如果会话不存在返回 None
        """
        async with self._lock:
            if session_id in self._sessions:
                session = self._sessions[session_id]
                return {
                    "preferred_business_ids": session.preferences.preferred_business_ids,
                    "operation_patterns": session.preferences.operation_patterns,
                    "document_types": session.preferences.document_types,
                    "interaction_style": session.preferences.interaction_style
                }
            return None

    async def get_session_stats(self) -> Dict[str, Any]:
        """
        获取会话统计信息

        Returns:
            统计信息字典
        """
        async with self._lock:
            current_time = time.time()
            active_sessions = 0
            expired_sessions = 0
            total_messages = 0

            for session_id, session in self._sessions.items():
                if current_time - session.last_accessed > self.session_ttl:
                    expired_sessions += 1
                else:
                    active_sessions += 1
                total_messages += len(session.messages)

            return {
                "total_sessions": len(self._sessions),
                "active_sessions": active_sessions,
                "expired_sessions": expired_sessions,
                "total_messages": total_messages,
                "max_sessions": self.max_sessions,
                "session_ttl": self.session_ttl
            }

    async def _cleanup_expired_sessions(self) -> None:
        """定期清理过期会话"""
        while self._running:
            try:
                await asyncio.sleep(300)  # 每5分钟清理一次

                if not self._running:
                    break

                async with self._lock:
                    current_time = time.time()
                    expired_keys = [
                        session_id for session_id, session in self._sessions.items()
                        if current_time - session.last_accessed > self.session_ttl
                    ]

                    for session_id in expired_keys:
                        del self._sessions[session_id]

                    if expired_keys:
                        logger.info(f"清理 {len(expired_keys)} 个过期会话")

            except Exception as e:
                logger.error(f"清理过期会话时出错: {e}")

    async def start(self) -> None:
        """启动会话管理器（在事件循环中调用）"""
        if self._running:
            return
        
        self._running = True
        
        # 启动清理任务
        try:
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_sessions())
            logger.info("会话管理器清理任务已启动")
        except RuntimeError:
            # 如果没有运行的事件循环，延迟到下次调用
            logger.warning("无法启动清理任务：没有运行的事件循环")

    async def shutdown(self) -> None:
        """关闭会话管理器"""
        self._running = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("会话管理器已关闭")


# 全局会话管理器实例
session_manager = LRUSessionManager(
    max_sessions=getattr(__import__('config').settings, 'MAX_SESSIONS', 1000),
    session_ttl=getattr(__import__('config').settings, 'SESSION_TTL', 3600)
)