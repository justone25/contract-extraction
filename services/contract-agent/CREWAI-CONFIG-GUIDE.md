# CrewAI 和 LangChain 配置指南

## 配置位置

### 1. 主要配置文件

**配置文件路径**: `contract-extraction/config/development.env`

这是所有服务的统一配置文件，Agent 服务会自动读取其中的 LLM 配置。

### 2. 配置代码位置

**配置读取代码**: `services/contract-agent/config.py`

该文件定义了 `Settings` 类，使用 `pydantic_settings` 自动从环境变量和配置文件中读取配置。

**LLM 使用代码**: `services/contract-agent/agent.py`

在 `load_llm()` 函数中使用配置创建 LLM 实例。

## 配置项说明

### 必需的配置项

在 `config/development.env` 文件中，需要配置以下 LLM 相关项：

```env
# Qwen3-32B Configuration (使用硅基流动 API)
QWEN_LLM_API_URL=https://api.siliconflow.cn/v1
QWEN_LLM_API_KEY=sk-elvcyfvvvwobgkiusktyrgttojdeknqiawjolzuzuqfloypt
QWEN_LLM_MODEL=Qwen/Qwen2.5-32B-Instruct
QWEN_LLM_MAX_TOKENS=30000
```

### 配置项说明

| 配置项 | 说明 | 示例值 |
|--------|------|--------|
| `QWEN_LLM_API_URL` | LLM API 的基础 URL | `https://api.siliconflow.cn/v1` |
| `QWEN_LLM_API_KEY` | LLM API 的密钥（必需） | `sk-xxx...` |
| `QWEN_LLM_MODEL` | 要使用的模型名称 | `Qwen/Qwen2.5-32B-Instruct` |
| `QWEN_LLM_MAX_TOKENS` | 最大 token 数 | `30000` |

## 从哪里获取配置值

### 1. 硅基流动 API (SiliconFlow) - 当前使用的服务

**获取 API Key**:
1. 访问 https://siliconflow.cn/
2. 注册/登录账号
3. 进入控制台，找到 API Keys 部分
4. 创建新的 API Key 或使用现有的
5. 复制 API Key（格式：`sk-xxx...`）

**API URL**: `https://api.siliconflow.cn/v1`

**可用模型**: 
- `Qwen/Qwen2.5-32B-Instruct`
- `Qwen/Qwen2.5-72B-Instruct`
- 其他支持的模型（查看硅基流动文档）

### 2. 其他支持的 API 提供商

#### OpenAI API（如果使用 OpenAI）

```env
QWEN_LLM_API_URL=https://api.openai.com/v1
QWEN_LLM_API_KEY=sk-proj-xxx...
QWEN_LLM_MODEL=gpt-4
```

**获取 API Key**:
1. 访问 https://platform.openai.com/
2. 注册/登录账号
3. 进入 API Keys 页面
4. 创建新的 API Key

#### 本地部署的模型（如使用 Ollama）

```env
QWEN_LLM_API_URL=http://localhost:11434/v1
QWEN_LLM_API_KEY=ollama  # Ollama 不需要密钥，但需要填写
QWEN_LLM_MODEL=qwen2.5:32b
```

#### 其他兼容 OpenAI 格式的 API

许多 LLM 服务提供商都兼容 OpenAI API 格式，只需：
1. 获取 API URL（通常是 `https://api.provider.com/v1`）
2. 获取 API Key
3. 查找支持的模型名称

## 配置验证

### 1. 检查配置是否正确加载

启动 Agent 服务后，查看日志输出：

```bash
cd services/contract-agent
source venv/bin/activate
python -c "from config import settings; print(f'API URL: {settings.QWEN_LLM_API_URL}'); print(f'Model: {settings.QWEN_LLM_MODEL}'); print(f'API Key: {settings.QWEN_LLM_API_KEY[:10]}...' if settings.QWEN_LLM_API_KEY else 'API Key: Not set')"
```

### 2. 测试 LLM 连接

创建一个测试脚本：

```python
# test_llm.py
from langchain_openai import ChatOpenAI
from config import settings

llm = ChatOpenAI(
    model=settings.QWEN_LLM_MODEL,
    base_url=settings.QWEN_LLM_API_URL,
    api_key=settings.QWEN_LLM_API_KEY,
    temperature=0.7,
    max_tokens=settings.QWEN_LLM_MAX_TOKENS,
)

response = llm.invoke("你好，请简单介绍一下自己")
print(response.content)
```

运行测试：
```bash
python test_llm.py
```

## 常见问题

### Q1: API Key 在哪里配置？

**A**: 在 `config/development.env` 文件中配置 `QWEN_LLM_API_KEY`。

### Q2: 如何知道 API Key 是否正确？

**A**: 
1. 运行上述测试脚本
2. 如果返回错误，检查 API Key 是否正确
3. 检查 API 服务是否可访问

### Q3: 可以同时使用多个 LLM 提供商吗？

**A**: 当前实现只支持一个 LLM 提供商。如果需要切换，修改 `config/development.env` 中的配置即可。

### Q4: 如何在不同环境使用不同配置？

**A**: 
1. 开发环境：使用 `config/development.env`
2. 生产环境：创建 `config/production.env`，并在部署时设置环境变量
3. 也可以通过环境变量直接覆盖配置

### Q5: CrewAI 需要特殊配置吗？

**A**: 不需要。CrewAI 会自动使用传入的 LangChain LLM 实例。代码中已经正确配置：

```python
from langchain_openai import ChatOpenAI
llm = ChatOpenAI(...)  # LangChain LLM
agent = Agent(..., llm=llm)  # CrewAI 会自动使用
```

## 环境变量优先级

配置读取顺序（优先级从高到低）：

1. **系统环境变量** - 直接设置的环境变量
2. **`config/development.env`** - 配置文件
3. **代码中的默认值** - `config.py` 中定义的默认值

例如，如果设置了环境变量：
```bash
export QWEN_LLM_API_KEY=sk-new-key
```

那么即使 `development.env` 中有配置，也会使用环境变量的值。

## 安全建议

1. **不要将 API Key 提交到 Git**
   - 将 `config/development.env` 添加到 `.gitignore`
   - 或者使用环境变量而不是配置文件

2. **使用不同的 Key 用于不同环境**
   - 开发环境使用测试 Key
   - 生产环境使用正式 Key

3. **定期轮换 API Key**
   - 定期更换 API Key 以提高安全性

## 当前配置检查

运行以下命令检查当前配置：

```bash
cd contract-extraction
grep "QWEN_LLM" config/development.env
```

应该看到类似输出：
```
QWEN_LLM_API_URL=https://api.siliconflow.cn/v1
QWEN_LLM_API_KEY=sk-elvcyfvvvwobgkiusktyrgttojdeknqiawjolzuzuqfloypt
QWEN_LLM_MODEL=Qwen/Qwen2.5-32B-Instruct
QWEN_LLM_MAX_TOKENS=30000
```

如果 `QWEN_LLM_API_KEY` 为空或无效，需要：
1. 登录硅基流动获取 API Key
2. 将 Key 填入 `config/development.env` 文件

