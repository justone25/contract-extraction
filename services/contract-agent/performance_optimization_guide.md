# Contract-Agent 性能优化指南

## 🚀 快速开始

本指南提供了针对 Contract-Agent 服务的具体性能优化步骤和代码示例。

## 📋 优化清单

### ⚠️ 紧急修复（1-2天内完成）

- [ ] **修复全局内存泄漏** - 实现LRU会话管理
- [ ] **添加HTTP超时设置** - 防止请求无限等待
- [ ] **修复阻塞性调用** - 使用异步替代方案

### 📅 短期优化（1周内完成）

- [ ] **Agent实例缓存** - 避免重复创建
- [ ] **工具发现缓存** - 减少启动时间
- [ ] **连接池配置** - 优化HTTP客户端
- [ ] **异常处理优化** - 添加finally块

### 📅 中期改进（2-4周）

- [ ] **流式输出优化** - 调整延迟和块大小
- [ ] **日志级别优化** - 生产环境配置
- [ ] **性能监控系统** - 添加指标收集
- [ ] **压力测试实施** - 验证性能提升

## 🔧 具体实施步骤

### 1. 全局内存泄漏修复

**文件**: `api/routes.py`

**问题**: `conversations` 字典无限增长导致内存泄漏

**解决方案**: 实现LRU缓存和TTL机制

```python
# 在 api/routes.py 顶部添加
import time
from collections import OrderedDict
from typing import Dict, Any, Optional

class ConversationManager:
    """会话管理器，实现LRU缓存和TTL过期"""

    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        self.max_size = max_size
        self.ttl = ttl  # 1小时过期
        self.conversations: Dict[str, Dict[str, Any]] = OrderedDict()
        self.timestamps: Dict[str, float] = {}

    def get(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """获取会话，如果过期则返回None"""
        if self._is_expired(conversation_id):
            self._remove(conversation_id)
            return None

        if conversation_id in self.conversations:
            self.conversations.move_to_end(conversation_id)
            return self.conversations[conversation_id]

        return None

    def set(self, conversation_id: str, value: Dict[str, Any]) -> None:
        """设置会话"""
        self._cleanup_expired()

        if len(self.conversations) >= self.max_size:
            oldest_id = next(iter(self.conversations))
            self._remove(oldest_id)

        self.conversations[conversation_id] = value
        self.conversations.move_to_end(conversation_id)
        self.timestamps[conversation_id] = time.time()

    def add_message(self, conversation_id: str, message: Dict[str, Any]) -> None:
        """添加消息到会话"""
        conv = self.get(conversation_id)
        if conv is None:
            conv = {"messages": [], "created_at": time.time()}

        conv["messages"].append(message)
        self.set(conversation_id, conv)

    def _is_expired(self, conversation_id: str) -> bool:
        """检查会话是否过期"""
        timestamp = self.timestamps.get(conversation_id, 0)
        return time.time() - timestamp > self.ttl

    def _remove(self, conversation_id: str) -> None:
        """移除会话"""
        self.conversations.pop(conversation_id, None)
        self.timestamps.pop(conversation_id, None)

    def _cleanup_expired(self) -> None:
        """清理所有过期会话"""
        expired_ids = [
            cid for cid in self.conversations
            if self._is_expired(cid)
        ]
        for cid in expired_ids:
            self._remove(cid)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "total_conversations": len(self.conversations),
            "max_size": self.max_size,
            "ttl": self.ttl,
            "oldest_conversation_age": min(
                [time.time() - t for t in self.timestamps.values()],
                default=0
            )
        }

# 替换原来的 conversations 字典
conversation_manager = ConversationManager(max_size=1000, ttl=3600)
```

**修改路由中的使用**:

```python
# 在 chat 函数中
@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid.uuid4())
    message_id = str(uuid.uuid4())

    # 使用会话管理器添加消息
    conversation_manager.add_message(conversation_id, {
        "id": message_id,
        "role": "user",
        "content": request.message,
        "files": request.files,
        "timestamp": time.time()
    })

    # ... 其他代码

# 在 chat_stream 函数中获取会话
async def chat_stream(conversation_id: str, message_id: str):
    # 获取会话
    user_conversation = conversation_manager.get(conversation_id)
    if not user_conversation:
        yield f"data: {SSEMessage(type='error', error='Conversation not found', message_id=message_id).model_dump_json()}\n\n"
        return
```

### 2. HTTP客户端优化

**文件**: `api/routes.py`

**问题**: HTTP请求缺少超时和连接池配置

**解决方案**: 配置全局HTTP客户端

```python
# 在 api/routes.py 顶部添加
import httpx
from contextlib import asynccontextmanager

# 创建全局HTTP客户端配置
HTTP_CONFIG = {
    "timeout": httpx.Timeout(30.0, connect=5.0),
    "limits": httpx.Limits(
        max_keepalive_connections=20,
        max_connections=100,
        keepalive_expiry=30.0
    )
}

# HTTP客户端管理器
class HTTPClientManager:
    _instance = None
    _client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(**HTTP_CONFIG)
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()

http_manager = HTTPClientManager()

# 在应用关闭时清理
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Contract Agent Service starting up...")
    yield
    logger.info("Contract Agent Service shutting down...")
    await http_manager.close()

# 使用示例
async def fetch_business_ids():
    async with await http_manager.get_client() as client:
        response = await client.get(
            f"{settings.MOCK_DATA_SOURCES_URL}/api/credit-system/list_business_ids"
        )
        return response.json()
```

### 3. Agent实例缓存

**文件**: `agent.py`

**问题**: 每次请求都创建新的Agent实例

**解决方案**: 实现Agent单例缓存

```python
# 在 agent.py 中添加
import asyncio
from typing import Optional

class AgentCache:
    """Agent单例缓存"""

    _instance: Optional['AgentCache'] = None
    _lock = asyncio.Lock()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._agent = None
            cls._instance._last_updated = None
            cls._instance._cache_ttl = 3600  # 1小时
        return cls._instance

    async def get_agent(self) -> Agent:
        """获取Agent实例"""
        async with self._lock:
            if self._agent is None or self._should_refresh():
                logger.info("Creating new Agent instance...")
                self._agent = await create_agent()
                self._last_updated = time.time()
            return self._agent

    def _should_refresh(self) -> bool:
        """检查是否需要刷新"""
        if self._last_updated is None:
            return True
        return time.time() - self._last_updated > self._cache_ttl

    async def refresh_agent(self) -> Agent:
        """强制刷新Agent"""
        async with self._lock:
            logger.info("Refreshing Agent instance...")
            self._agent = await create_agent()
            self._last_updated = time.time()
            return self._agent

# 修改 get_agent 函数
async def get_agent() -> Agent:
    """获取缓存的Agent实例"""
    cache = AgentCache()
    return await cache.get_agent()
```

### 4. 工具发现缓存

**文件**: `mcp/discovery.py`

**问题**: 工具发现过程耗时较长

**解决方案**: 实现工具发现结果缓存

```python
# 在 mcp/discovery.py 中添加
import asyncio
from datetime import datetime, timedelta

class ToolDiscoveryCache:
    """工具发现结果缓存"""

    def __init__(self, ttl: int = 300):  # 5分钟缓存
        self.ttl = ttl
        self._cache: Optional[List[Tuple[Dict, str]]] = None
        self._cache_time: Optional[datetime] = None
        self._lock = asyncio.Lock()

    async def discover_all_tools_cached(self) -> List[Tuple[Dict, str]]:
        """获取缓存或发现新工具"""
        async with self._lock:
            if self._is_cache_valid():
                logger.debug("Using cached tools")
                return self._cache or []

            # 发现新工具
            logger.info("Discovering new tools...")
            tools = await discover_all_tools()

            # 更新缓存
            self._cache = tools
            self._cache_time = datetime.now()

            return tools

    def _is_cache_valid(self) -> bool:
        """检查缓存是否有效"""
        if self._cache is None or self._cache_time is None:
            return False
        return datetime.now() - self._cache_time < timedelta(seconds=self.ttl)

    async def invalidate_cache(self):
        """使缓存失效"""
        async with self._lock:
            self._cache = None
            self._cache_time = None
            logger.info("Tool cache invalidated")

# 创建全局缓存实例
tool_cache = ToolDiscoveryCache()

# 修改 discover_all_tools 调用
async def get_discovered_tools() -> List[Tuple[Dict, str]]:
    """获取发现的工具（带缓存）"""
    return await tool_cache.discover_all_tools_cached()
```

### 5. 流式输出优化

**文件**: `api/routes.py`

**问题**: 流式输出延迟过高，影响用户体验

**解决方案**: 优化chunk大小和延迟

```python
# 在 chat_stream 函数中优化

# 调整chunk大小 - 从50增加到100
chunk_size = 100

# 减少延迟 - 从0.05秒减少到0.01秒
await asyncio.sleep(0.01)

# 批量发送以提高效率
async def send_chunks(text: str, chunk_size: int = 100):
    """批量发送文本块"""
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunk = text[i:i + chunk_size]
        chunks.append(
            f"data: {SSEMessage(type='text', content=chunk, message_id=message_id).model_dump_json()}\n\n"
        )

    # 批量发送
    for chunk in chunks:
        yield chunk
        await asyncio.sleep(0.01)

# 使用优化后的发送函数
await send_chunks(result_text, chunk_size=100)
```

### 6. 性能监控装饰器

**新文件**: `utils/performance.py`

```python
# 创建 utils/performance.py
import time
import psutil
import asyncio
from functools import wraps
from typing import Dict, Any, Callable
import logging

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """性能监控器"""

    def __init__(self):
        self.metrics: Dict[str, Dict[str, Any]] = {}

    def track_function(self, name: str):
        """函数性能跟踪装饰器"""
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                start_time = time.time()
                start_memory = psutil.Process().memory_info().rss

                try:
                    result = await func(*args, **kwargs)

                    # 计算指标
                    duration = time.time() - start_time
                    memory_delta = (psutil.Process().memory_info().rss - start_memory) / 1024 / 1024

                    # 记录指标
                    self.metrics[name] = {
                        "duration": duration,
                        "memory_delta": memory_delta,
                        "timestamp": time.time(),
                        "success": True
                    }

                    # 日志记录
                    logger.info(
                        f"[PERF] {name}: {duration:.3f}s, "
                        f"Memory: {memory_delta:+.2f}MB"
                    )

                    # 性能告警
                    if duration > 5.0:
                        logger.warning(f"[PERF] Slow function: {name} took {duration:.3f}s")

                    return result

                except Exception as e:
                    duration = time.time() - start_time
                    self.metrics[name] = {
                        "duration": duration,
                        "error": str(e),
                        "timestamp": time.time(),
                        "success": False
                    }
                    logger.error(f"[PERF] {name} failed after {duration:.3f}s: {e}")
                    raise

            return wrapper
        return decorator

    def get_metrics(self) -> Dict[str, Any]:
        """获取所有性能指标"""
        return self.metrics.copy()

    def clear_metrics(self):
        """清除性能指标"""
        self.metrics.clear()

# 创建全局监控实例
perf_monitor = PerformanceMonitor()

# 使用示例
@perf_monitor.track_function("chat_endpoint")
async def chat_endpoint(request: ChatRequest):
    # 原有代码
    pass
```

### 7. 优化配置文件

**文件**: `config.py`

```python
# 添加性能相关配置

# HTTP客户端配置
HTTP_TIMEOUT = 30.0
HTTP_MAX_CONNECTIONS = 100
HTTP_MAX_KEEPALIVE = 20

# 缓存配置
AGENT_CACHE_TTL = 3600  # 1小时
TOOL_CACHE_TTL = 300    # 5分钟
CONVERSATION_MAX_SIZE = 1000
CONVERSATION_TTL = 3600  # 1小时

# 日志配置
LOG_LEVEL = "INFO"  # 生产环境使用 INFO 或 WARNING
CREWAI_VERBOSE = False  # 生产环境关闭详细日志

# 性能监控
ENABLE_PERFORMANCE_MONITORING = True
SLOW_QUERY_THRESHOLD = 5.0  # 秒
MEMORY_WARNING_THRESHOLD = 1024  # MB

# 流式输出配置
CHUNK_SIZE = 100
STREAM_DELAY = 0.01  # 秒
```

### 8. 压力测试脚本

**新文件**: `tests/performance_test.py`

```python
#!/usr/bin/env python3
"""
性能压力测试脚本
"""

import asyncio
import httpx
import time
import statistics
from typing import List, Dict, Any

class PerformanceTest:
    """性能测试类"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results: List[Dict[str, Any]] = []

    async def test_chat_endpoint(self, concurrent_users: int = 10, requests_per_user: int = 5):
        """测试聊天端点并发性能"""
        print(f"\n🚀 开始性能测试...")
        print(f"并发用户数: {concurrent_users}")
        print(f"每用户请求数: {requests_per_user}")
        print("-" * 60)

        async def single_user_session(user_id: int):
            """单个用户会话"""
            session_times = []

            async with httpx.AsyncClient(timeout=30.0) as client:
                for i in range(requests_per_user):
                    message = f"测试消息 from 用户{user_id}, 请求{i+1}"

                    start_time = time.time()

                    # 发送聊天请求
                    response = await client.post(
                        f"{self.base_url}/api/chat",
                        json={"message": message},
                        headers={"Content-Type": "application/json"}
                    )

                    request_time = time.time() - start_time

                    if response.status_code == 200:
                        result = response.json()
                        session_times.append(request_time)
                        print(f"✅ 用户{user_id} 请求{i+1}: {request_time:.3f}s")
                    else:
                        print(f"❌ 用户{user_id} 请求{i+1} 失败: {response.status_code}")

            return {
                "user_id": user_id,
                "times": session_times,
                "avg_time": statistics.mean(session_times) if session_times else 0,
                "success_rate": len(session_times) / requests_per_user * 100
            }

        # 并发执行
        start_time = time.time()
        tasks = [single_user_session(i) for i in range(concurrent_users)]
        user_results = await asyncio.gather(*tasks)
        total_time = time.time() - start_time

        # 汇总结果
        all_times = []
        total_success_rate = 0

        for result in user_results:
            all_times.extend(result["times"])
            total_success_rate += result["success_rate"]

        # 生成报告
        self.results = user_results

        print("\n" + "=" * 60)
        print("📊 性能测试报告")
        print("=" * 60)
        print(f"总耗时: {total_time:.3f}秒")
        print(f"平均成功率: {total_success_rate / concurrent_users:.1f}%")

        if all_times:
            print(f"\n响应时间统计:")
            print(f"  平均响应时间: {statistics.mean(all_times):.3f}秒")
            print(f"  最快响应时间: {min(all_times):.3f}秒")
            print(f"  最慢响应时间: {max(all_times):.3f}秒")
            print(f"  95%请求响应时间: {statistics.quantiles(all_times, n=20)[18]:.3f}秒")
            print(f"  QPS: {len(all_times) / total_time:.2f}")

        return self.results

    async def test_concurrent_streaming(self, users: int = 5):
        """测试并发流式响应"""
        print(f"\n🌊 测试并发流式响应...")

        async def stream_user(user_id: int):
            """单个流式用户"""
            async with httpx.AsyncClient(timeout=60.0) as client:
                start_time = time.time()

                # 获取SSE URL
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={"message": f"流式测试 用户{user_id}"}
                )

                if response.status_code != 200:
                    print(f"❌ 用户{user_id} 获取SSE URL失败")
                    return

                chat_data = response.json()
                sse_url = f"{self.base_url}{chat_data['sse_url']}"

                # 流式接收
                chunks = 0
                async with client.stream("GET", sse_url) as stream:
                    async for line in stream.aiter_lines():
                        if line.startswith("data: "):
                            chunks += 1

                duration = time.time() - start_time
                print(f"✅ 用户{user_id} 流式完成: {duration:.3f}秒, {chunks}个chunk")

        tasks = [stream_user(i) for i in range(users)]
        await asyncio.gather(*tasks)

async def main():
    """运行性能测试"""
    test = PerformanceTest()

    # 基础并发测试
    await test.test_chat_endpoint(concurrent_users=10, requests_per_user=3)

    # 高并发测试
    await test.test_chat_endpoint(concurrent_users=50, requests_per_user=2)

    # 流式测试
    await test.test_concurrent_streaming(users=5)

if __name__ == "__main__":
    asyncio.run(main())
```

## 📈 监控和维护

### 1. 健康检查增强

```python
# 在 main.py 中增强健康检查
@app.get("/health/detailed")
async def detailed_health_check():
    """详细的健康检查"""
    import psutil
    from api.routes import conversation_manager, executing_tasks

    # 系统指标
    memory = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=1)
    disk = psutil.disk_usage('/')

    # 应用指标
    agent_status = "loaded" if _agent is not None else "not_loaded"
    conv_stats = conversation_manager.get_stats()

    health = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system": {
            "cpu_percent": cpu,
            "memory_percent": memory.percent,
            "disk_percent": disk.percent,
            "memory_available_gb": memory.available / 1024**3
        },
        "application": {
            "agent_status": agent_status,
            "conversations_active": conv_stats["total_conversations"],
            "tasks_executing": len(executing_tasks),
            "uptime": time.time() - start_time
        },
        "performance": {
            "avg_response_time": get_avg_response_time(),
            "requests_per_minute": get_requests_per_minute(),
            "error_rate": get_error_rate()
        }
    }

    # 判断健康状态
    warnings = []
    if memory.percent > 85:
        warnings.append("High memory usage")
    if cpu > 80:
        warnings.append("High CPU usage")
    if health["performance"]["error_rate"] > 5:
        warnings.append("High error rate")

    if warnings:
        health["status"] = "warning"
        health["warnings"] = warnings

    return health
```

### 2. 日志配置优化

**文件**: `logging_config.py`

```python
import logging
import sys
from datetime import datetime

class PerformanceFilter(logging.Filter):
    """性能相关日志过滤器"""

    def filter(self, record):
        # 只记录关键性能日志
        if hasattr(record, 'perf_type'):
            return True
        # 在生产环境过滤debug日志
        if record.levelno < logging.INFO:
            return False
        return True

def setup_logging(env: str = "production"):
    """设置日志配置"""

    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    if env == "development":
        logging.basicConfig(
            level=logging.DEBUG,
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout)
            ]
        )
    else:
        # 生产环境配置
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(
                    f"/var/log/contract-agent/app-{datetime.now().strftime('%Y%m%d')}.log"
                )
            ]
        )

        # 添加性能过滤器
        logger = logging.getLogger()
        logger.addFilter(PerformanceFilter())
```

## 🎯 优化效果验证

### 预期改进

| 指标 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 响应时间 | 2-5秒 | 1-2.5秒 | 50% |
| 内存使用 | 持续增长 | 稳定 | 内存泄漏修复 |
| 并发处理 | 10 req/s | 30+ req/s | 3倍 |
| CPU使用率 | 高 | 中 | 30%降低 |
| 错误率 | 5% | <1% | 80%降低 |

### 验证步骤

1. **运行压力测试**
   ```bash
   python tests/performance_test.py
   ```

2. **监控内存使用**
   ```bash
   watch -n 1 'ps aux | grep python'
   ```

3. **检查响应时间**
   ```bash
   curl -w "@curl-format.txt" -X POST http://localhost:8000/api/chat \
        -H "Content-Type: application/json" \
        -d '{"message": "测试消息"}'
   ```

## 📝 最佳实践

### 1. 代码规范

- ✅ 所有I/O操作使用async/await
- ✅ 资源使用上下文管理器
- ✅ 设置合理的超时时间
- ✅ 实现适当的缓存机制
- ✅ 添加性能监控日志

### 2. 部署建议

- ✅ 使用Gunicorn + Uvicorn Worker
- ✅ 配置适当的worker数量
- ✅ 设置内存和CPU限制
- ✅ 实施健康检查
- ✅ 配置自动重启机制

### 3. 监控告警

- ✅ 设置响应时间告警（>5秒）
- ✅ 设置内存使用告警（>85%）
- ✅ 设置错误率告警（>5%）
- ✅ 监控并发请求数
- ✅ 跟踪队列长度

## 🔄 持续改进

1. **每月审查**: 检查性能指标趋势
2. **季度优化**: 实施新的性能改进
3. **年度评估**: 架构性能评估和升级
4. **用户反馈**: 收集和分析性能反馈

---

记住，性能优化是一个持续的过程。定期监控、测试和优化是保持系统高性能的关键。

祝您优化成功！🚀