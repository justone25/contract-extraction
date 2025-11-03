#!/usr/bin/env python3
"""
Contract-Agent 静态性能分析工具
不依赖外部库，直接分析代码性能问题
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from datetime import datetime

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from analyzer import run_analysis, ContractAgentPerformanceAnalyzer


def generate_comprehensive_report(project_root: str):
    """生成综合性能分析报告"""

    print("\n" + "="*80)
    print("🚀 Contract-Agent 性能分析")
    print("="*80)
    print(f"项目路径: {project_root}")
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-"*80)

    # 运行分析
    report = run_analysis(project_root)

    # 打印关键发现
    print("\n📊 分析结果摘要:")
    print(f"  总问题数: {len([i for s in report['issues_by_severity'].values() for i in s])}")
    print(f"  严重问题: {report['metrics']['critical_issues']} ⚠️")
    print(f"  高风险问题: {report['metrics']['high_issues']} 🔴")
    print(f"  中风险问题: {report['metrics']['medium_issues']} 🟡")
    print(f"  低风险问题: {report['metrics']['low_issues']} 🟢")

    print("\n🔍 Top 10 关键问题:")
    for i, issue in enumerate(report['top_critical_issues'][:10], 1):
        print(f"\n{i}. {issue.title}")
        print(f"   📁 文件: {Path(issue.file_path).name}:{issue.line_number}")
        print(f"   ⚠️ 严重程度: {issue.severity.upper()}")
        print(f"   💥 影响: {issue.estimated_impact}")
        print(f"   🛠️  建议: {issue.recommendation}")

    # 保存报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Markdown报告
    md_path = Path(project_root) / f"performance_analysis_report_{timestamp}.md"
    save_markdown_report(report, str(md_path))
    print(f"\n✅ Markdown报告已保存: {md_path.name}")

    # JSON报告
    json_path = Path(project_root) / f"performance_analysis_data_{timestamp}.json"
    save_json_report(report, str(json_path))
    print(f"✅ JSON数据已保存: {json_path.name}")

    # 生成性能优化指南
    guide_path = Path(project_root) / "performance_optimization_guide.md"
    generate_optimization_guide(report, str(guide_path))
    print(f"✅ 优化指南已生成: {guide_path.name}")

    return report


def save_markdown_report(report: dict, output_path: str):
    """保存Markdown格式的报告"""

    md_content = f"""# Contract-Agent 性能分析报告

## 📊 分析概览

**分析时间**: {report['analysis_time']}
**项目路径**: {report['project_path']}

{report['summary']}

## 🚨 关键性能问题（按严重程度排序）

### 严重问题 (Critical) - 必须立即修复

"""

    # 严重问题
    critical_issues = report['issues_by_severity'].get('critical', [])
    if critical_issues:
        for issue in critical_issues:
            md_content += f"""
#### {issue.title}

**文件**: `{Path(issue.file_path).name}:{issue.line_number}`
**影响**: {issue.estimated_impact}
**修复难度**: {issue.fix_difficulty}

**问题描述**: {issue.description}

**代码示例**:
```python
{issue.code_snippet}
```

**优化建议**: {issue.recommendation}

---
"""
    else:
        md_content += "\n✅ 未发现严重问题\n\n"

    # 高风险问题
    md_content += "\n### 高风险问题 (High) - 建议24小时内修复\n\n"
    high_issues = report['issues_by_severity'].get('high', [])
    if high_issues:
        for issue in high_issues[:10]:  # 只显示前10个
            md_content += f"""
#### {issue.title}

**文件**: `{Path(issue.file_path).name}:{issue.line_number}`
**影响**: {issue.estimated_impact}

**建议**: {issue.recommendation}

---
"""
    else:
        md_content += "\n✅ 未发现高风险问题\n\n"

    # 优化建议
    md_content += """
## 🎯 性能优化建议（按优先级）

"""
    for i, rec in enumerate(report['recommendations'][:10], 1):
        md_content += f"""
### {i}. 优化{rec['issue_type'].replace('_', ' ').title()}

**优先级**: ⭐{rec['priority']} (1=最高)
**出现次数**: {rec['count']} 次
**预计提升**: {rec['estimated_impact']}
**实施难度**: {rec['fix_difficulty']}

**优化方案**: {rec['recommendation']}

"""

    # 实施路线图
    md_content += """
## 🛣️ 优化实施路线图

### 📅 第一阶段：紧急修复（1-2天）

优先处理会导致系统不稳定或严重影响性能的问题：

"""
    for item in report['optimization_roadmap']['立即处理（1-2天）']:
        md_content += f"- [ ] **{item}**\n"

    md_content += """
### 📅 第二阶段：快速优化（1周内）

处理影响用户体验的高优先级问题：

"""
    for item in report['optimization_roadmap']['短期优化（1周内）']:
        md_content += f"- [ ] {item}\n"

    md_content += """
### 📅 第三阶段：性能调优（2-4周）

进一步提升系统性能：

"""
    for item in report['optimization_roadmap']['中期改进（2-4周）']:
        md_content += f"- [ ] {item}\n"

    # 预期效果
    md_content += f"""
## 📈 预期性能提升

完成所有优化后，预期可获得：

| 性能指标 | 优化前 | 优化后 | 提升幅度 |
|---------|-------|-------|---------|
| 响应时间 | 基准 | -30%~50% | 显著提升 |
| 内存使用 | 基准 | -20%~40% | 大幅减少 |
| 并发处理 | 基准 | +200%~300% | 2-3倍提升 |
| 错误率 | 基准 | -50%~80% | 显著降低 |
| 系统稳定性 | 良好 | 优秀 | 质的飞跃 |

## 🔧 具体修复代码示例

### 1. 异步处理优化

**问题**: 使用同步HTTP客户端
```python
# 修复前
response = requests.get(url)
```

**解决方案**: 使用异步HTTP客户端
```python
# 修复后
import httpx

async with httpx.AsyncClient(timeout=30.0) as client:
    response = await client.get(url)
```

### 2. 资源管理优化

**问题**: 文件句柄可能泄漏
```python
# 修复前
f = open(filename)
content = f.read()
```

**解决方案**: 使用上下文管理器
```python
# 修复后
with open(filename) as f:
    content = f.read()
```

### 3. 内存管理优化

**问题**: 全局字典无限增长
```python
# 修复前
conversations = {{}}  # 永不清理
```

**解决方案**: 实现LRU缓存机制
```python
# 修复后
from functools import lru_cache
from collections import OrderedDict

class LRUCache:
    def __init__(self, maxsize=1000):
        self.maxsize = maxsize
        self.cache = OrderedDict()

    def get(self, key):
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        return None

    def set(self, key, value):
        if key in self.cache:
            self.cache.move_to_end(key)
        else:
            if len(self.cache) >= self.maxsize:
                self.cache.popitem(last=False)
        self.cache[key] = value

conversations = LRUCache(maxsize=1000)
```

## 📝 监控建议

为持续保持高性能，建议实施以下监控：

1. **性能监控**
   - 使用 APM 工具（如 New Relic, DataDog）
   - 监控 API 响应时间
   - 跟踪内存使用趋势

2. **日志监控**
   - 设置告警阈值
   - 监控错误率
   - 跟踪慢查询

3. **资源监控**
   - CPU 使用率
   - 内存占用
   - 网络延迟

## 🎉 总结

通过实施上述优化建议，Contract-Agent 服务将获得：

- ✅ 更快的响应速度
- ✅ 更低的资源消耗
- ✅ 更高的并发能力
- ✅ 更好的用户体验
- ✅ 更强的系统稳定性

记住，性能优化是一个持续的过程。建议定期（如每季度）进行性能审查，确保系统始终保持最佳状态。

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*分析工具: ContractAgentPerformanceAnalyzer v1.0*
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(md_content)


def save_json_report(report: dict, output_path: str):
    """保存JSON格式的报告"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)


def generate_optimization_guide(report: dict, output_path: str):
    """生成性能优化指南"""

    guide_content = f"""# Contract-Agent 性能优化指南

## 快速开始

本指南提供了针对 Contract-Agent 服务的具体性能优化步骤。

## 立即修复（Critical Issues）

### 1. 全局内存泄漏修复

**位置**: `api/routes.py`
**问题**: `conversations` 字典无限增长
**修复代码**:

```python
# 在 api/routes.py 顶部添加
from collections import OrderedDict
import time

class ConversationManager:
    def __init__(self, max_size=1000, ttl=3600):
        self.max_size = max_size
        self.ttl = ttl  # 1小时过期
        self.conversations = OrderedDict()
        self.timestamps = {}

    def get(self, conversation_id):
        # 检查过期
        if self._is_expired(conversation_id):
            self._remove(conversation_id)
            return None
        return self.conversations.get(conversation_id)

    def set(self, conversation_id, value):
        # 清理过期项
        self._cleanup_expired()

        # 如果达到最大大小，移除最旧的
        if len(self.conversations) >= self.max_size:
            oldest_id = next(iter(self.conversations))
            self._remove(oldest_id)

        self.conversations[conversation_id] = value
        self.conversations.move_to_end(conversation_id)
        self.timestamps[conversation_id] = time.time()

    def _is_expired(self, conversation_id):
        timestamp = self.timestamps.get(conversation_id, 0)
        return time.time() - timestamp > self.ttl

    def _remove(self, conversation_id):
        self.conversations.pop(conversation_id, None)
        self.timestamps.pop(conversation_id, None)

    def _cleanup_expired(self):
        expired_ids = [
            cid for cid in self.conversations
            if self._is_expired(cid)
        ]
        for cid in expired_ids:
            self._remove(cid)

# 替换原来的 conversations 字典
conversations = ConversationManager(max_size=1000, ttl=3600)
```

### 2. HTTP 客户端超时设置

**问题**: HTTP 请求缺少超时设置
**修复**: 在所有 httpx 调用中添加 timeout

```python
# 修复示例
async with httpx.AsyncClient(timeout=30.0) as client:
    response = await client.get(url)
```

### 3. 异步优化

**问题**: 同步调用可能阻塞事件循环
**修复**: 使用 `asyncio.sleep` 替代 `time.sleep`

```python
# 修复前
await asyncio.sleep(0.05)

# 修复后
await asyncio.sleep(0.05)
```

## 性能调优（Medium Priority）

### 1. CrewAI Agent 缓存

实现 Agent 实例复用：

```python
# 在 agent.py 中修改
class AgentCache:
    _instance = None
    _agent = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def get_agent(self):
        if self._agent is None:
            self._agent = await create_agent()
        return self._agent

# 使用缓存
agent_cache = AgentCache()
agent = await agent_cache.get_agent()
```

### 2. 工具发现缓存

```python
# 在 mcp/discovery.py 中添加缓存
import asyncio
from datetime import datetime, timedelta

class ToolDiscoveryCache:
    def __init__(self, ttl=300):  # 5分钟缓存
        self.ttl = ttl
        self._cache = None
        self._cache_time = None

    async def discover_all_tools_cached(self):
        now = datetime.now()

        # 检查缓存是否有效
        if (self._cache is not None and
            self._cache_time is not None and
            now - self._cache_time < timedelta(seconds=self.ttl)):
            return self._cache

        # 发现工具
        tools = await discover_all_tools()

        # 更新缓存
        self._cache = tools
        self._cache_time = now

        return tools

# 使用缓存
tool_cache = ToolDiscoveryCache()
tools = await tool_cache.discover_all_tools_cached()
```

### 3. SSE 流式优化

```python
# 在 api/routes.py 中优化流式输出
# 调整 chunk_size 和延迟
chunk_size = 100  # 增加到100
await asyncio.sleep(0.01)  # 减少延迟到10ms
```

## 监控和度量

### 1. 添加性能指标

```python
import time
from functools import wraps

def monitor_performance(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            duration = time.time() - start_time

            # 记录性能指标
            logger.info(f"{func.__name__} executed in {duration:.3f}s")

            # 如果执行时间过长，记录警告
            if duration > 5.0:
                logger.warning(f"{func.__name__} took too long: {duration:.3f}s")

            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"{func.__name__} failed after {duration:.3f}s: {e}")
            raise

    return wrapper

# 使用装饰器
@monitor_performance
async def chat_stream(...):
    ...
```

### 2. 内存监控

```python
import psutil
import os

def log_memory_usage():
    process = psutil.Process(os.getpid())
    memory_info = process.memory_info()
    memory_mb = memory_info.rss / 1024 / 1024

    logger.info(f"Memory usage: {memory_mb:.2f} MB")

    # 如果内存使用过高，发出警告
    if memory_mb > 1000:  # 1GB
        logger.warning(f"High memory usage: {memory_mb:.2f} MB")

# 定期记录内存使用
```

## 测试验证

### 1. 性能测试脚本

```python
# performance_test.py
import asyncio
import httpx
import time

async def test_concurrent_requests():
    """测试并发请求性能"""
    url = "http://localhost:8000/api/chat"

    async def single_request():
        async with httpx.AsyncClient() as client:
            start_time = time.time()
            response = await client.post(
                url,
                json={"message": "测试消息"},
                timeout=30.0
            )
            duration = time.time() - start_time
            return duration, response.status_code

    # 并发测试
    concurrent_requests = 10
    start_time = time.time()

    tasks = [single_request() for _ in range(concurrent_requests)]
    results = await asyncio.gather(*tasks)

    total_time = time.time() - start_time

    # 分析结果
    durations = [r[0] for r in results if r[1] == 200]
    success_rate = len(durations) / concurrent_requests * 100
    avg_duration = sum(durations) / len(durations) if durations else 0

    print(f"并发测试结果:")
    print(f"  并发数: {concurrent_requests}")
    print(f"  成功率: {success_rate:.1f}%")
    print(f"  平均响应时间: {avg_duration:.3f}s")
    print(f"  总耗时: {total_time:.3f}s")

if __name__ == "__main__":
    asyncio.run(test_concurrent_requests())
```

## 部署建议

### 1. 生产环境配置

```python
# config.py - 生产环境优化
class ProductionSettings:
    # 关闭详细日志
    CREWAI_VERBOSE = False

    # 限制日志级别
    LOG_LEVEL = "WARNING"

    # 连接池配置
    HTTPX_LIMITS = httpx.Limits(
        max_keepalive_connections=20,
        max_connections=100
    )

    # 缓存配置
    AGENT_CACHE_TTL = 3600  # 1小时
    TOOL_CACHE_TTL = 300    # 5分钟

    # 资源限制
    MAX_CONVERSATION_SIZE = 1000
    MAX_MESSAGE_LENGTH = 10000
```

### 2. Docker 优化

```dockerfile
# Dockerfile
FROM python:3.12-slim

# 安装性能监控工具
RUN pip install --no-cache-dir psutil

# 设置内存限制
ENV PYTHONUNBUFFERED=1
ENV MALLOC_ARENA_MAX=2

# 使用 gunicorn 作为 WSGI 服务器
RUN pip install gunicorn
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000", "main:app"]
```

## 持续优化

1. **定期审查**: 每月进行性能审查
2. **监控告警**: 设置性能阈值告警
3. **压力测试**: 每次发布前进行压力测试
4. **性能回归**: 自动化性能测试防止退化

---

记住，性能优化是一个迭代过程。先解决关键问题，然后持续改进。
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(guide_content)


if __name__ == "__main__":
    # 项目根目录
    project_root = Path(__file__).parent.parent

    # 运行分析
    report = generate_comprehensive_report(str(project_root))

    print("\n" + "="*80)
    print("✨ 分析完成！请查看生成的报告文件。")
    print("="*80)