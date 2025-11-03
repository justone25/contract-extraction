"""
高性能 HTTP 客户端配置
提供连接池、超时、重试机制等功能
"""
import httpx
import asyncio
import logging
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import time

logger = logging.getLogger(__name__)


class HTTPClientManager:
    """HTTP 客户端管理器，提供连接池和优化的配置"""

    def __init__(self):
        """初始化 HTTP 客户端管理器"""
        self._client: Optional[httpx.AsyncClient] = None
        self._timeout = httpx.Timeout(
            connect=10.0,    # 连接超时
            read=60.0,       # 读取超时
            write=10.0,      # 写入超时
            pool=10.0        # 连接池超时
        )
        self._limits = httpx.Limits(
            max_keepalive_connections=20,
            max_connections=100
        )

    @asynccontextmanager
    async def get_client(self) -> httpx.AsyncClient:
        """
        获取 HTTP 客户端实例（带连接池）

        Returns:
            配置好的 httpx.AsyncClient 实例
        """
        if self._client is None:
            # 检查是否支持 HTTP/2
            try:
                import h2
                http2_enabled = True
            except ImportError:
                http2_enabled = False
                logger.warning("h2 包未安装，HTTP/2 已禁用。如需启用，请运行: pip install httpx[http2]")
            
            self._client = httpx.AsyncClient(
                timeout=self._timeout,
                limits=self._limits,
                http2=http2_enabled,  # 根据是否安装 h2 包决定是否启用 HTTP/2
                verify=False,  # 开发环境可关闭SSL验证
                follow_redirects=True,
            )
            logger.info(f"HTTP 客户端已初始化，HTTP/2: {http2_enabled}，连接池已启用")

        yield self._client

    async def close(self):
        """关闭 HTTP 客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.info("HTTP 客户端已关闭")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# 全局 HTTP 客户端管理器
http_client_manager = HTTPClientManager()


class HTTPRequestHandler:
    """HTTP 请求处理器，提供重试和错误处理"""

    def __init__(self, max_retries: int = 3, retry_delay: float = 1.0):
        """
        初始化请求处理器

        Args:
            max_retries: 最大重试次数
            retry_delay: 重试延迟（秒）
        """
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    async def request_with_retry(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> httpx.Response:
        """
        带重试机制的 HTTP 请求

        Args:
            method: HTTP 方法
            url: 请求 URL
            **kwargs: 其他请求参数

        Returns:
            HTTP 响应对象

        Raises:
            httpx.HTTPError: 所有重试失败后的最后一个错误
        """
        last_exception = None

        for attempt in range(self.max_retries + 1):
            try:
                async with http_client_manager.get_client() as client:
                    start_time = time.time()

                    response = await client.request(method, url, **kwargs)

                    elapsed = time.time() - start_time
                    logger.debug(f"HTTP {method} {url} 完成，耗时: {elapsed:.2f}s")

                    return response

            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_exception = e
                if attempt < self.max_retries:
                    delay = self.retry_delay * (2 ** attempt)  # 指数退避
                    logger.warning(f"HTTP 请求失败，{delay:.1f}s 后重试 (尝试 {attempt + 1}/{self.max_retries + 1}): {e}")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"HTTP 请求重试失败: {e}")
                    raise

            except httpx.HTTPStatusError as e:
                # 对于 4xx 错误不重试
                if 400 <= e.response.status_code < 500:
                    raise
                last_exception = e
                if attempt < self.max_retries:
                    delay = self.retry_delay * (2 ** attempt)
                    logger.warning(f"HTTP {e.response.status_code} 错误，{delay:.1f}s 后重试 (尝试 {attempt + 1}/{self.max_retries + 1})")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"HTTP 请求重试失败: {e}")
                    raise

            except Exception as e:
                last_exception = e
                if attempt < self.max_retries:
                    delay = self.retry_delay * (2 ** attempt)
                    logger.warning(f"HTTP 请求异常，{delay:.1f}s 后重试 (尝试 {attempt + 1}/{self.max_retries + 1}): {e}")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"HTTP 请求异常，重试失败: {e}")
                    raise

        # 这里不应该到达，但以防万一
        raise last_exception

    async def post_json(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> httpx.Response:
        """
        发送 JSON POST 请求

        Args:
            url: 请求 URL
            data: 请求数据
            headers: 请求头
            **kwargs: 其他参数

        Returns:
            HTTP 响应对象
        """
        if headers is None:
            headers = {}

        headers.setdefault("Content-Type", "application/json")

        if data is not None:
            # httpx 使用 json 参数自动序列化 dict 并设置正确的 Content-Type
            kwargs["json"] = data

        return await self.request_with_retry("POST", url, headers=headers, **kwargs)

    async def post_form(
        self,
        url: str,
        files: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> httpx.Response:
        """
        发送表单 POST 请求

        Args:
            url: 请求 URL
            files: 文件数据
            data: 表单数据
            **kwargs: 其他参数

        Returns:
            HTTP 响应对象
        """
        return await self.request_with_retry("POST", url, files=files, data=data, **kwargs)

    async def get(
        self,
        url: str,
        **kwargs
    ) -> httpx.Response:
        """
        发送 GET 请求

        Args:
            url: 请求 URL
            **kwargs: 其他参数

        Returns:
            HTTP 响应对象
        """
        return await self.request_with_retry("GET", url, **kwargs)


# 全局请求处理器实例
http_handler = HTTPRequestHandler()