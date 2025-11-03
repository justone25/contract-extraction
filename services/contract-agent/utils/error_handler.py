"""
高性能错误处理机制
提供统一的错误处理、重试和降级策略
"""
import asyncio
import logging
import time
import traceback
from typing import Optional, Dict, Any, Callable, Type, Union
from functools import wraps
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """错误类别"""
    NETWORK = "network"
    AGENT = "agent"
    VALIDATION = "validation"
    SYSTEM = "system"
    BUSINESS = "business"


@dataclass
class ErrorContext:
    """错误上下文信息"""
    error_id: str
    timestamp: float
    severity: ErrorSeverity
    category: ErrorCategory
    message: str
    details: Optional[Dict[str, Any]] = None
    stack_trace: Optional[str] = None
    retry_count: int = 0
    user_id: Optional[str] = None
    request_id: Optional[str] = None


class CircuitBreaker:
    """熔断器实现"""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception
    ):
        """
        初始化熔断器

        Args:
            failure_threshold: 失败阈值
            recovery_timeout: 恢复超时时间
            expected_exception: 预期异常类型
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception

        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def __call__(self, func):
        """装饰器实现"""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if self.state == "OPEN":
                if time.time() - self.last_failure_time > self.recovery_timeout:
                    self.state = "HALF_OPEN"
                    logger.info("熔断器状态变为 HALF_OPEN")
                else:
                    raise Exception("熔断器开启，服务暂时不可用")

            try:
                result = await func(*args, **kwargs)
                if self.state == "HALF_OPEN":
                    self.state = "CLOSED"
                    self.failure_count = 0
                    logger.info("熔断器状态恢复为 CLOSED")
                return result

            except self.expected_exception as e:
                self.failure_count += 1
                self.last_failure_time = time.time()

                if self.failure_count >= self.failure_threshold:
                    self.state = "OPEN"
                    logger.warning(f"熔断器开启，失败次数: {self.failure_count}")

                raise e

        return wrapper


class RetryHandler:
    """重试处理器"""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        """
        初始化重试处理器

        Args:
            max_retries: 最大重试次数
            base_delay: 基础延迟时间
            max_delay: 最大延迟时间
            exponential_base: 指数退避基数
            jitter: 是否添加随机抖动
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter

    def __call__(
        self,
        exceptions: Union[Type[Exception], tuple] = Exception,
        on_retry: Optional[Callable] = None
    ):
        """装饰器实现"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                last_exception = None

                for attempt in range(self.max_retries + 1):
                    try:
                        return await func(*args, **kwargs)

                    except exceptions as e:
                        last_exception = e

                        if attempt == self.max_retries:
                            logger.error(f"重试失败，已达最大重试次数: {self.max_retries}")
                            break

                        # 计算延迟时间
                        delay = min(
                            self.base_delay * (self.exponential_base ** attempt),
                            self.max_delay
                        )

                        # 添加随机抖动
                        if self.jitter:
                            import random
                            delay *= (0.5 + random.random() * 0.5)

                        logger.warning(f"第 {attempt + 1} 次尝试失败，{delay:.2f}s 后重试: {e}")

                        # 调用重试回调
                        if on_retry:
                            try:
                                await on_retry(e, attempt + 1, delay)
                            except Exception as callback_error:
                                logger.error(f"重试回调执行失败: {callback_error}")

                        await asyncio.sleep(delay)

                raise last_exception

            return wrapper
        return decorator


class ErrorHandler:
    """统一错误处理器"""

    def __init__(self):
        """初始化错误处理器"""
        self.error_history: list[ErrorContext] = []
        self.error_callbacks: Dict[ErrorCategory, list[Callable]] = {
            category: [] for category in ErrorCategory
        }

    def create_error_context(
        self,
        error: Exception,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> ErrorContext:
        """
        创建错误上下文

        Args:
            error: 异常对象
            severity: 严重程度
            category: 错误类别
            details: 详细信息
            user_id: 用户ID
            request_id: 请求ID

        Returns:
            错误上下文
        """
        import uuid

        return ErrorContext(
            error_id=str(uuid.uuid4()),
            timestamp=time.time(),
            severity=severity,
            category=category,
            message=str(error),
            details=details,
            stack_trace=traceback.format_exc(),
            user_id=user_id,
            request_id=request_id
        )

    def record_error(self, context: ErrorContext):
        """
        记录错误

        Args:
            context: 错误上下文
        """
        self.error_history.append(context)

        # 保持历史记录在合理范围内
        if len(self.error_history) > 1000:
            self.error_history = self.error_history[-500:]

        # 记录日志
        log_level = {
            ErrorSeverity.LOW: logging.INFO,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL
        }.get(context.severity, logging.ERROR)

        logger.log(
            log_level,
            f"错误记录 [{context.category.value}/{context.severity.value}]: {context.message}",
            extra={
                "error_id": context.error_id,
                "category": context.category.value,
                "severity": context.severity.value,
                "details": context.details
            }
        )

        # 调用错误回调
        for callback in self.error_callbacks[context.category]:
            try:
                callback(context)
            except Exception as e:
                logger.error(f"错误回调执行失败: {e}")

    def register_error_callback(
        self,
        category: ErrorCategory,
        callback: Callable[[ErrorContext], None]
    ):
        """
        注册错误回调

        Args:
            category: 错误类别
            callback: 回调函数
        """
        self.error_callbacks[category].append(callback)

    def get_error_stats(
        self,
        time_window: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        获取错误统计

        Args:
            time_window: 时间窗口（秒）

        Returns:
            错误统计信息
        """
        current_time = time.time()
        filtered_errors = []

        if time_window:
            filtered_errors = [
                error for error in self.error_history
                if current_time - error.timestamp <= time_window
            ]
        else:
            filtered_errors = self.error_history

        if not filtered_errors:
            return {
                "total_errors": 0,
                "by_severity": {},
                "by_category": {},
                "recent_errors": []
            }

        # 按严重程度统计
        by_severity = {}
        for severity in ErrorSeverity:
            count = sum(1 for e in filtered_errors if e.severity == severity)
            if count > 0:
                by_severity[severity.value] = count

        # 按类别统计
        by_category = {}
        for category in ErrorCategory:
            count = sum(1 for e in filtered_errors if e.category == category)
            if count > 0:
                by_category[category.value] = count

        # 最近错误
        recent_errors = filtered_errors[-10:]

        return {
            "total_errors": len(filtered_errors),
            "by_severity": by_severity,
            "by_category": by_category,
            "recent_errors": [
                {
                    "error_id": e.error_id,
                    "timestamp": e.timestamp,
                    "severity": e.severity.value,
                    "category": e.category.value,
                    "message": e.message
                }
                for e in recent_errors
            ]
        }


# 全局错误处理器实例
error_handler = ErrorHandler()

# 常用装饰器实例
circuit_breaker = CircuitBreaker
retry_handler = RetryHandler


def handle_errors(
    severity: ErrorSeverity = ErrorSeverity.MEDIUM,
    category: ErrorCategory = ErrorCategory.SYSTEM,
    reraise: bool = True
):
    """
    错误处理装饰器

    Args:
        severity: 错误严重程度
        category: 错误类别
        reraise: 是否重新抛出异常
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                context = error_handler.create_error_context(
                    error=e,
                    severity=severity,
                    category=category,
                    details={
                        "function": func.__name__,
                        "module": func.__module__,
                        "args_count": len(args),
                        "kwargs_keys": list(kwargs.keys())
                    }
                )
                error_handler.record_error(context)

                if reraise:
                    raise e

        return wrapper
    return decorator


# 便捷函数
def record_error(
    error: Exception,
    severity: ErrorSeverity = ErrorSeverity.MEDIUM,
    category: ErrorCategory = ErrorCategory.SYSTEM,
    details: Optional[Dict[str, Any]] = None
):
    """
    记录错误（便捷函数）

    Args:
        error: 异常对象
        severity: 严重程度
        category: 类别
        details: 详细信息
    """
    context = error_handler.create_error_context(
        error=error,
        severity=severity,
        category=category,
        details=details
    )
    error_handler.record_error(context)


def get_error_stats(time_window: Optional[float] = None) -> Dict[str, Any]:
    """
    获取错误统计（便捷函数）

    Args:
        time_window: 时间窗口

    Returns:
        错误统计
    """
    return error_handler.get_error_stats(time_window)