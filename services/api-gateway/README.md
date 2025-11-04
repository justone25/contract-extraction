# API Gateway Service

合同提取系统统一入口服务

## 功能

- **统一路由**：为所有后端服务提供统一的 API 入口
- **核心接口**：`POST /api/v1/contract-check` - 批量合同校验接口（供放款系统调用）
- **服务转发**：转发请求到各个后端服务
- **健康检查**：提供健康检查和各服务状态监控
- **日志记录**：统一的请求日志和错误处理

## 快速开始

### 1. 设置环境

```bash
# 创建虚拟环境（首次）
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

编辑 `../../config/development.env`，确保以下配置正确：

```env
# API Gateway 配置
API_GATEWAY_PORT=8000

# 后端服务地址
DOCUMENT_INGESTOR_URL=http://localhost:8001
FIELD_EXTRACTOR_URL=http://localhost:8002
RULE_ENGINE_URL=http://localhost:8082
REPORT_WRITER_URL=http://localhost:8004
CONTRACT_AGENT_URL=http://localhost:8006
MOCK_DATA_SOURCES_URL=http://localhost:8083
```

### 3. 运行服务

```bash
# 方式1：直接运行
python main.py

# 方式2：使用 uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

服务将在 `http://localhost:8000` 启动。

## API 文档

启动服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 核心接口

### POST /api/v1/contract-check

批量合同校验接口（供放款系统调用）

**请求体**：
```json
{
  "business_id": "BIZ20240101001",
  "document_ids": ["doc1", "doc2"],  // 可选，不提供则查询该业务的所有文档
  "rule_set": ["R1", "R2", "R3"],    // 可选，不提供则执行所有规则
  "trigger_user": "user123",         // 可选
  "auto_extract_fields": true,       // 是否自动提取字段（默认 true）
  "save_to_db": true                 // 是否保存结果到数据库（默认 true）
}
```

**响应**：
```json
{
  "business_id": "BIZ20240101001",
  "batch_id": "batch-uuid",
  "status": "completed",
  "total_rules": 29,
  "passed_rules": 25,
  "warning_rules": 2,
  "error_rules": 2,
  "start_time": "2024-01-01T10:00:00",
  "end_time": "2024-01-01T10:00:05",
  "duration_ms": 5000.0,
  "results": [
    {
      "rule_id": "R1",
      "rule_name": "金额一致性校验",
      "passed": false,
      "status": "error",
      "message": "借款合同金额与信贷系统不一致",
      "error_message": "...",
      "remedy_suggestion": "...",
      "evidence": {...}
    }
  ],
  "extracted_fields": {...},
  "confirmation_status": "pending_manual_review"
}
```

**使用示例**：
```bash
curl -X POST "http://localhost:8000/api/v1/contract-check" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ20240101001",
    "rule_set": ["R1", "R2", "R3"]
  }'
```

## 其他接口

### 健康检查

```bash
# API Gateway 健康检查
GET /health

# 所有服务的健康状态
GET /health/services
```

### 文档相关（转发到 document-ingestor）

```bash
# 获取文档信息
GET /api/v1/documents/{document_id}

# 获取业务的所有文档
GET /api/v1/documents/business/{business_id}
```

### 报告相关（转发到 report-writer）

```bash
# 获取报告信息
GET /api/v1/reports/{business_id}
```

## 服务路由

API Gateway 将请求转发到以下后端服务：

| 路径前缀 | 后端服务 | 端口 |
|---------|---------|------|
| `/api/v1/documents/*` | document-ingestor | 8001 |
| `/api/v1/reports/*` | report-writer | 8004 |
| `/api/v1/contract-check` | 内部处理（调用多个服务） | - |

## 配置说明

### 环境变量

- `API_GATEWAY_PORT`: API Gateway 服务端口（默认 8000）
- `DOCUMENT_INGESTOR_URL`: 文档摄取服务地址
- `FIELD_EXTRACTOR_URL`: 字段提取服务地址
- `RULE_ENGINE_URL`: 规则引擎服务地址
- `REPORT_WRITER_URL`: 报告生成服务地址
- `CONTRACT_AGENT_URL`: 合同代理服务地址
- `MOCK_DATA_SOURCES_URL`: 模拟数据源服务地址
- `REQUEST_TIMEOUT`: 请求超时时间（秒，默认 300）

### CORS 配置

默认允许所有来源（`*`），生产环境应限制具体域名。

## 部署说明

### 外网部署

使用 Cloudflare Tunnel 或其他内网穿透工具：

```bash
# 示例：使用 Cloudflare Tunnel
cloudflared tunnel --url http://localhost:8000
```

### 内网部署

直接启动服务，确保各后端服务可访问：

```bash
# 启动所有服务
./scripts/start-all.sh

# 或单独启动 API Gateway
cd services/api-gateway
python main.py
```

## 开发说明

### 添加新路由

1. 在 `routes.py` 中添加新的路由函数
2. 使用 `forward_request()` 函数转发请求到后端服务
3. 更新 `README.md` 文档

### 错误处理

- 使用 `HTTPException` 抛出 HTTP 错误
- 全局异常处理器会捕获所有未处理的异常
- 所有错误都会记录到日志

## 待办事项

- [ ] 实现完整的字段提取流程（当前跳过）
- [ ] 添加请求限流和认证
- [ ] 添加请求缓存
- [ ] 添加监控和指标收集
- [ ] 支持批量文档上传

