"""
性能监控模块
提供实时性能指标收集和分析
"""
import time
import asyncio
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from collections import deque, defaultdict
import threading

logger = logging.getLogger(__name__)

# psutil 是可选的，如果导入失败则禁用系统指标收集
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logger.warning("psutil 未安装，系统指标收集功能将被禁用。建议运行: pip install psutil")


@dataclass
class PerformanceMetric:
    """性能指标数据结构"""
    name: str
    value: float
    timestamp: float
    unit: str = ""
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class RequestMetrics:
    """请求指标数据结构"""
    start_time: float
    end_time: Optional[float] = None
    method: str = ""
    path: str = ""
    status_code: Optional[int] = None
    error: Optional[str] = None


class PerformanceMonitor:
    """高性能监控器"""

    def __init__(
        self,
        max_metrics_history: int = 1000,
        max_request_history: int = 100,
        collect_interval: int = 30  # 30秒
    ):
        """
        初始化性能监控器

        Args:
            max_metrics_history: 最大指标历史记录数
            max_request_history: 最大请求历史记录数
            collect_interval: 系统指标收集间隔（秒）
        """
        self.max_metrics_history = max_metrics_history
        self.max_request_history = max_request_history
        self.collect_interval = collect_interval

        # 存储指标数据
        self._metrics: deque = deque(maxlen=max_metrics_history)
        self._requests: deque = deque(maxlen=max_request_history)
        self._active_requests: Dict[str, RequestMetrics] = {}

        # 统计数据
        self._request_stats = defaultdict(int)
        self._response_time_stats = deque(maxlen=1000)  # 最近1000个响应时间

        # 锁
        self._lock = threading.Lock()
        self._async_lock = asyncio.Lock()

        # 后台任务
        self._collect_task: Optional[asyncio.Task] = None
        self._running = False

    def start(self):
        """启动性能监控"""
        self._running = True
        self._collect_task = asyncio.create_task(self._collect_system_metrics())
        logger.info("性能监控已启动")

    async def stop(self):
        """停止性能监控"""
        self._running = False
        if self._collect_task:
            self._collect_task.cancel()
            try:
                await self._collect_task
            except asyncio.CancelledError:
                pass
        logger.info("性能监控已停止")

    def record_request_start(self, request_id: str, method: str, path: str) -> str:
        """
        记录请求开始

        Args:
            request_id: 请求ID
            method: HTTP方法
            path: 请求路径

        Returns:
            请求ID
        """
        with self._lock:
            self._active_requests[request_id] = RequestMetrics(
                start_time=time.time(),
                method=method,
                path=path
            )
        return request_id

    def record_request_end(
        self,
        request_id: str,
        status_code: int,
        error: Optional[str] = None
    ):
        """
        记录请求结束

        Args:
            request_id: 请求ID
            status_code: 状态码
            error: 错误信息
        """
        with self._lock:
            if request_id in self._active_requests:
                request = self._active_requests[request_id]
                request.end_time = time.time()
                request.status_code = status_code
                request.error = error

                # 移动到历史记录
                self._requests.append(request)
                del self._active_requests[request_id]

                # 更新统计
                self._update_request_stats(request)

    def _update_request_stats(self, request: RequestMetrics):
        """更新请求统计"""
        if request.end_time is None:
            return

        response_time = request.end_time - request.start_time
        self._response_time_stats.append(response_time)

        # 状态码统计
        self._request_stats[f"status_{request.status_code}"] += 1

        # 路径统计
        path_key = f"path_{request.path.replace('/', '_')}"
        self._request_stats[path_key] += 1

        # 错误统计
        if request.error:
            self._request_stats["error_count"] += 1

    def record_metric(
        self,
        name: str,
        value: float,
        unit: str = "",
        tags: Optional[Dict[str, str]] = None
    ):
        """
        记录自定义指标

        Args:
            name: 指标名称
            value: 指标值
            unit: 单位
            tags: 标签
        """
        metric = PerformanceMetric(
            name=name,
            value=value,
            timestamp=time.time(),
            unit=unit,
            tags=tags or {}
        )

        with self._lock:
            self._metrics.append(metric)

    async def _collect_system_metrics(self):
        """收集系统指标的后台任务"""
        if not PSUTIL_AVAILABLE:
            logger.warning("psutil 不可用，跳过系统指标收集")
            return
            
        while self._running:
            try:
                await asyncio.sleep(self.collect_interval)

                if not self._running:
                    break

                # CPU 使用率
                cpu_percent = psutil.cpu_percent(interval=1)
                self.record_metric("system_cpu_percent", cpu_percent, "%")

                # 内存使用
                memory = psutil.virtual_memory()
                self.record_metric("system_memory_percent", memory.percent, "%")
                self.record_metric("system_memory_used_mb", memory.used / 1024 / 1024, "MB")

                # 进程信息
                process = psutil.Process()
                process_memory = process.memory_info()
                self.record_metric("process_memory_mb", process_memory.rss / 1024 / 1024, "MB")
                self.record_metric("process_cpu_percent", process.cpu_percent(), "%")

                # 活跃连接数
                active_connections = len(self._active_requests)
                self.record_metric("active_requests", active_connections, "count")

            except Exception as e:
                logger.error(f"收集系统指标时出错: {e}")

    def get_metrics_summary(self) -> Dict[str, Any]:
        """获取指标摘要"""
        with self._lock:
            # 响应时间统计
            response_times = list(self._response_time_stats)
            if response_times:
                avg_response_time = sum(response_times) / len(response_times)
                max_response_time = max(response_times)
                min_response_time = min(response_times)
            else:
                avg_response_time = max_response_time = min_response_time = 0

            # 最近指标
            recent_metrics = list(self._metrics)[-10:]  # 最近10个指标

            return {
                "timestamp": time.time(),
                "active_requests": len(self._active_requests),
                "total_requests": len(self._requests),
                "response_time": {
                    "average": avg_response_time,
                    "max": max_response_time,
                    "min": min_response_time,
                    "count": len(response_times)
                },
                "request_stats": dict(self._request_stats),
                "recent_metrics": [
                    {
                        "name": m.name,
                        "value": m.value,
                        "unit": m.unit,
                        "timestamp": m.timestamp
                    }
                    for m in recent_metrics
                ]
            }

    def get_request_metrics(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取请求指标"""
        with self._lock:
            requests = list(self._requests)[-limit:]
            return [
                {
                    "start_time": r.start_time,
                    "end_time": r.end_time,
                    "duration": (r.end_time or time.time()) - r.start_time,
                    "method": r.method,
                    "path": r.path,
                    "status_code": r.status_code,
                    "error": r.error
                }
                for r in requests
            ]

    async def get_performance_report(self) -> Dict[str, Any]:
        """获取完整的性能报告"""
        return {
            "summary": self.get_metrics_summary(),
            "recent_requests": self.get_request_metrics(20),
            "system_health": await self._check_system_health()
        }

    async def _check_system_health(self) -> Dict[str, Any]:
        """检查系统健康状态"""
        if not PSUTIL_AVAILABLE:
            # 如果没有 psutil，只返回基本的请求和响应时间统计
            active_requests = len(self._active_requests)
            response_times = list(self._response_time_stats)
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            return {
                "overall_status": "healthy",
                "psutil_available": False,
                "cpu": {
                    "percent": None,
                    "status": "unknown"
                },
                "memory": {
                    "percent": None,
                    "used_mb": None,
                    "status": "unknown"
                },
                "requests": {
                    "active": active_requests,
                    "status": "healthy" if active_requests < 50 else "warning" if active_requests < 100 else "critical"
                },
                "response_time": {
                    "average": avg_response_time,
                    "status": "healthy" if avg_response_time < 5 else "warning" if avg_response_time < 10 else "critical"
                }
            }
            
        try:
            # CPU 检查
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_status = "healthy" if cpu_percent < 80 else "warning" if cpu_percent < 95 else "critical"

            # 内存检查
            memory = psutil.virtual_memory()
            memory_status = "healthy" if memory.percent < 80 else "warning" if memory.percent < 95 else "critical"

            # 活跃请求检查
            active_requests = len(self._active_requests)
            requests_status = "healthy" if active_requests < 50 else "warning" if active_requests < 100 else "critical"

            # 平均响应时间检查
            response_times = list(self._response_time_stats)
            if response_times:
                avg_response_time = sum(response_times) / len(response_times)
                response_status = "healthy" if avg_response_time < 5 else "warning" if avg_response_time < 10 else "critical"
            else:
                response_status = "healthy"

            overall_status = "healthy"
            if any(status == "critical" for status in [cpu_status, memory_status, requests_status, response_status]):
                overall_status = "critical"
            elif any(status == "warning" for status in [cpu_status, memory_status, requests_status, response_status]):
                overall_status = "warning"

            return {
                "overall_status": overall_status,
                "psutil_available": True,
                "cpu": {
                    "percent": cpu_percent,
                    "status": cpu_status
                },
                "memory": {
                    "percent": memory.percent,
                    "used_mb": memory.used / 1024 / 1024,
                    "status": memory_status
                },
                "requests": {
                    "active": active_requests,
                    "status": requests_status
                },
                "response_time": {
                    "average": avg_response_time if response_times else 0,
                    "status": response_status
                }
            }

        except Exception as e:
            logger.error(f"检查系统健康状态时出错: {e}")
            return {
                "overall_status": "unknown",
                "error": str(e)
            }


# 全局性能监控器实例
performance_monitor = PerformanceMonitor()


def start_performance_monitoring():
    """启动性能监控（便捷函数）"""
    performance_monitor.start()


async def stop_performance_monitoring():
    """停止性能监控（便捷函数）"""
    await performance_monitor.stop()


def record_request_start(request_id: str, method: str, path: str) -> str:
    """记录请求开始（便捷函数）"""
    return performance_monitor.record_request_start(request_id, method, path)


def record_request_end(request_id: str, status_code: int, error: Optional[str] = None):
    """记录请求结束（便捷函数）"""
    performance_monitor.record_request_end(request_id, status_code, error)


def record_metric(name: str, value: float, unit: str = "", tags: Optional[Dict[str, str]] = None):
    """记录指标（便捷函数）"""
    performance_monitor.record_metric(name, value, unit, tags)


async def get_performance_report() -> Dict[str, Any]:
    """获取性能报告（便捷函数）"""
    return await performance_monitor.get_performance_report()