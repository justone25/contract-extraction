"""
高性能 Agent 缓存管理器
提供 Agent 实例缓存、健康检查和自动重建功能
"""
import asyncio
import time
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from crewai import Agent
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)


@dataclass
class AgentCacheEntry:
    """Agent 缓存条目"""
    agent: Agent
    created_at: float
    last_used: float
    usage_count: int
    is_healthy: bool
    health_check_time: Optional[float] = None


class AgentCacheManager:
    """高性能 Agent 缓存管理器"""

    def __init__(
        self,
        max_cache_age: int = 3600,  # 1小时
        max_idle_time: int = 1800,   # 30分钟
        health_check_interval: int = 300,  # 5分钟
        enable_health_check: bool = True
    ):
        """
        初始化 Agent 缓存管理器

        Args:
            max_cache_age: 最大缓存时间（秒）
            max_idle_time: 最大空闲时间（秒）
            health_check_interval: 健康检查间隔（秒）
            enable_health_check: 是否启用健康检查
        """
        self.max_cache_age = max_cache_age
        self.max_idle_time = max_idle_time
        self.health_check_interval = health_check_interval
        self.enable_health_check = enable_health_check

        self._cache: Optional[AgentCacheEntry] = None
        self._lock = asyncio.Lock()
        self._health_check_task: Optional[asyncio.Task] = None
        self._running = False  # 初始化为 False，等待启动

    @asynccontextmanager
    async def get_agent(self) -> Agent:
        """
        获取可用的 Agent 实例（带缓存和健康检查）

        Returns:
            可用的 Agent 实例
        """
        async with self._lock:
            # 检查缓存是否存在且有效
            if self._is_cache_valid():
                entry = self._cache
                entry.last_used = time.time()
                entry.usage_count += 1
                logger.debug(f"使用缓存的 Agent 实例 (使用次数: {entry.usage_count})")
                yield entry.agent
                return

            # 缓存无效，创建新的 Agent
            logger.info("缓存无效，创建新的 Agent 实例...")
            try:
                # 导入 create_agent 函数（避免循环导入）
                from agent import create_agent

                # 创建新的 Agent
                agent = await create_agent()
                current_time = time.time()

                # 更新缓存
                self._cache = AgentCacheEntry(
                    agent=agent,
                    created_at=current_time,
                    last_used=current_time,
                    usage_count=1,
                    is_healthy=True,
                    health_check_time=current_time
                )

                logger.info("✅ 新 Agent 实例创建并缓存成功")
                yield agent

            except Exception as e:
                logger.error(f"❌ 创建 Agent 实例失败: {e}", exc_info=True)
                raise

    def _is_cache_valid(self) -> bool:
        """检查缓存是否有效"""
        if self._cache is None:
            return False

        current_time = time.time()
        entry = self._cache

        # 检查缓存年龄
        if current_time - entry.created_at > self.max_cache_age:
            logger.info("Agent 缓存已过期")
            return False

        # 检查空闲时间
        if current_time - entry.last_used > self.max_idle_time:
            logger.info("Agent 缓存空闲时间过长")
            return False

        # 检查健康状态
        if self.enable_health_check and not entry.is_healthy:
            logger.warning("Agent 缓存不健康")
            return False

        return True

    async def _health_check_loop(self):
        """定期健康检查循环"""
        while self._running:
            try:
                await asyncio.sleep(self.health_check_interval)

                if not self._running:
                    break

                await self._perform_health_check()

            except Exception as e:
                logger.error(f"健康检查循环出错: {e}")

    async def _perform_health_check(self):
        """执行 Agent 健康检查"""
        async with self._lock:
            if self._cache is None:
                return

            entry = self._cache
            current_time = time.time()

            # 如果最近已经检查过，跳过
            if (entry.health_check_time and
                current_time - entry.health_check_time < self.health_check_interval):
                return

            try:
                # 执行简单的健康检查
                agent = entry.agent

                # 检查 Agent 基本属性
                if not hasattr(agent, 'role') or not agent.role:
                    raise Exception("Agent role 属性缺失")

                if not hasattr(agent, 'tools') or not agent.tools:
                    raise Exception("Agent tools 属性缺失")

                # 检查工具是否可用
                for tool in agent.tools:
                    if not hasattr(tool, 'name') or not tool.name:
                        raise Exception(f"工具 {tool} 属性不完整")

                # 健康检查通过
                entry.is_healthy = True
                entry.health_check_time = current_time
                logger.debug("Agent 健康检查通过")

            except Exception as e:
                logger.warning(f"Agent 健康检查失败: {e}")
                entry.is_healthy = False
                entry.health_check_time = current_time

    async def invalidate_cache(self):
        """手动使缓存失效"""
        async with self._lock:
            if self._cache:
                logger.info("手动使 Agent 缓存失效")
                self._cache = None

    async def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        async with self._lock:
            current_time = time.time()

            if self._cache is None:
                return {
                    "cached": False,
                    "cache_age": None,
                    "usage_count": 0,
                    "last_used": None,
                    "is_healthy": False
                }

            entry = self._cache
            return {
                "cached": True,
                "cache_age": current_time - entry.created_at,
                "idle_time": current_time - entry.last_used,
                "usage_count": entry.usage_count,
                "last_used": entry.last_used,
                "is_healthy": entry.is_healthy,
                "last_health_check": entry.health_check_time
            }

    async def start(self):
        """启动缓存管理器（在事件循环中调用）"""
        if self._running:
            return
        
        self._running = True
        
        # 启动健康检查任务
        if self.enable_health_check:
            try:
                self._health_check_task = asyncio.create_task(self._health_check_loop())
                logger.info("Agent 缓存管理器健康检查任务已启动")
            except RuntimeError:
                # 如果没有运行的事件循环，延迟到下次调用
                logger.warning("无法启动健康检查任务：没有运行的事件循环")

    async def shutdown(self):
        """关闭缓存管理器"""
        self._running = False

        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass

        logger.info("Agent 缓存管理器已关闭")


# 全局 Agent 缓存管理器
agent_cache_manager = AgentCacheManager()


async def get_cached_agent() -> Agent:
    """获取缓存的 Agent 实例（便捷函数）"""
    async with agent_cache_manager.get_agent() as agent:
        return agent


async def invalidate_agent_cache():
    """使 Agent 缓存失效（便捷函数）"""
    await agent_cache_manager.invalidate_cache()


async def get_agent_cache_stats() -> Dict[str, Any]:
    """获取 Agent 缓存统计（便捷函数）"""
    return await agent_cache_manager.get_cache_stats()