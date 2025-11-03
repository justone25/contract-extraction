# Contract Agent Service

合同校验 Agent 服务，基于 CrewAI 和 MCP 协议。

## 功能特性

- **动态工具发现**: 自动发现所有 MCP 服务的工具
- **智能 Agent**: 使用 CrewAI 和 Qwen2.5-32B 创建合同校验专家
- **流式响应**: 支持 SSE 流式返回 Agent 响应
- **工具集成**: 自动集成所有服务的 MCP 工具

## 快速开始

### 安装依赖

```bash
cd services/contract-agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 启动服务

```bash
./start.sh
```

或使用 uvicorn：

```bash
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8006
```

### 检查服务状态

```bash
curl http://localhost:8006/health
```

### 查看可用工具

```bash
curl http://localhost:8006/api/tools
```

## API 文档

启动服务后访问: http://localhost:8006/docs

## 配置

服务配置从 `config/development.env` 读取：

- `CONTRACT_AGENT_PORT`: Agent 服务端口（默认 8006）
- `QWEN_LLM_API_URL`: LLM API 地址
- `QWEN_LLM_API_KEY`: LLM API Key
- `QWEN_LLM_MODEL`: LLM 模型名称

MCP 服务端点配置在 `config.py` 中：

- `DOCUMENT_INGESTOR_URL`: 文档摄取服务
- `FIELD_EXTRACTOR_URL`: 字段提取服务
- `RULE_ENGINE_URL`: 规则引擎服务
- `REPORT_WRITER_URL`: 报告生成服务

## 架构

```
contract-agent/
├── main.py              # FastAPI 主应用
├── agent.py             # CrewAI Agent 定义
├── config.py            # 配置管理
├── mcp/
│   ├── client.py        # MCP 协议客户端
│   ├── discovery.py     # 工具自动发现
│   ├── tool_wrapper.py  # 工具包装器
│   └── registry.py      # 工具注册表
└── api/
    ├── routes.py        # API 路由
    └── models.py        # 数据模型
```

## 工作流程

1. **服务启动**: 加载配置，初始化 MCP 客户端
2. **工具发现**: 自动发现所有服务的 MCP 工具
3. **Agent 创建**: 使用发现的工具创建 CrewAI Agent
4. **请求处理**: 接收用户消息，调用 Agent 处理
5. **流式响应**: 通过 SSE 流式返回 Agent 响应

## 开发

### 添加新工具

Agent 会自动发现新添加的 MCP 工具，无需修改代码。

### 调试

查看日志：
```bash
tail -f /tmp/contract-agent.log
```

测试工具发现：
```python
from mcp.discovery import discover_all_tools
tools = await discover_all_tools()
print(f"Discovered {len(tools)} tools")
```

## 故障排查

### Agent 无法启动

1. 检查所有 MCP 服务是否运行
2. 检查 LLM API 配置是否正确
3. 查看日志文件

### 工具发现失败

1. 检查服务 URL 是否正确
2. 检查服务是否响应 `/mcp` 端点
3. 查看 MCP 客户端日志

### LLM 调用失败

1. 检查 API Key 是否正确
2. 检查网络连接
3. 检查 API 配额

