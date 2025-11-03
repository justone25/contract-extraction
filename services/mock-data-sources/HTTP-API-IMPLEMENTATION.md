# Mock Data Sources HTTP API 实现

## 概述

为 mock-data-sources 服务添加了 HTTP REST API 接口，使其可以同时支持：
1. **MCP 协议** - 供 Dify Agent 调用
2. **HTTP API** - 供其他服务（如 rule-engine）内部调用

## 架构

```
┌──────────────────────────────────────────────────────────────┐
│                      Dify Workflow                           │
└────────┬─────────────────────────────────────────┬──────────┘
         │ MCP                                     │ MCP
         │                                         │
    ┌────▼──────┐                            ┌────▼──────┐
    │   Rule    │                            │   Mock    │
    │  Engine   │                            │   Data    │
    │           │                            │ Sources   │
    │           │                            │           │
    │ MCP+API   │                            │ MCP+API   │
    └────┬──────┘                            └─────▲─────┘
         │                                         │
         │ HTTP API (内部调用)                      │
         └─────────────────────────────────────────┘
```

## 实现的文件

### 1. api_server.py

**功能**: FastAPI HTTP 服务器

**端口**: 8083

**特性**:
- RESTful API 设计
- 自动生成 API 文档（Swagger UI）
- 统一的响应格式
- 完善的错误处理
- 日志记录

### 2. start-api-server.sh

**功能**: API 服务器启动脚本

**使用**:
```bash
cd contract-extraction/services/mock-data-sources
./start-api-server.sh
```

### 3. test_api.sh

**功能**: API 测试脚本

**使用**:
```bash
./test_api.sh
```

## API 端点

### 信贷系统 API

#### 1. 获取额度信息
```
GET /api/credit-system/get_quota_info?business_id={business_id}

Response:
{
  "status": "success",
  "data": {
    "business_id": "BIZ20240101001",
    "quota_usage_amount": 1000000.00,
    "available_quota": 5000000.00,
    ...
  }
}
```

#### 2. 获取还款计划
```
GET /api/credit-system/get_repayment_plan?business_id={business_id}
```

#### 3. 获取合同登记信息
```
GET /api/credit-system/get_contract_info?business_id={business_id}
```

#### 4. 获取定价信息
```
GET /api/credit-system/get_pricing_info?business_id={business_id}

Response:
{
  "status": "success",
  "data": {
    "business_id": "BIZ20240101001",
    "final_rate": 0.045,
    "base_rate": 0.04,
    ...
  }
}
```

### 企业信息 API

#### 1. 查询企业信息
```
GET /api/enterprise-info?identifier={企业名称或信用代码}

Response:
{
  "status": "success",
  "data": {
    "basic_info": {
      "company_name": "某某科技有限公司",
      "credit_code": "91110000XXXXXXXXXX",
      ...
    },
    "shareholders": [...]
  }
}
```

#### 2. 验证法定代表人
```
GET /api/enterprise-info/verify-legal-rep?enterprise_name={企业名称}&legal_representative={姓名}

Response:
{
  "status": "success",
  "data": {
    "enterprise_name": "某某科技有限公司",
    "legal_representative": "张三",
    "is_valid": true,
    "message": "验证通过"
  }
}
```

#### 3. 验证统一社会信用代码
```
GET /api/enterprise-info/verify-credit-code?enterprise_name={企业名称}&credit_code={信用代码}
```

### 身份核查 API

#### 1. 验证身份信息
```
GET /api/identity-check?id_number={身份证号}&name={姓名}

Response:
{
  "status": "success",
  "data": {
    "name": "张三",
    "id_number": "110101199001011234",
    "is_valid": true,
    "name_match": true,
    "message": "身份验证通过"
  }
}
```

#### 2. 获取身份信息详情
```
GET /api/identity-check/info?id_number={身份证号}
```

#### 3. 检查黑名单
```
GET /api/identity-check/blacklist?id_number={身份证号}

Response:
{
  "status": "success",
  "data": {
    "id_number": "110101199001011234",
    "is_blacklisted": false,
    "message": "不在黑名单中"
  }
}
```

### 健康检查

```
GET /health

Response:
{
  "status": "healthy",
  "service": "mock-data-sources",
  "version": "1.0.0"
}
```

## 响应格式

### 成功响应
```json
{
  "status": "success",
  "data": {
    // 实际数据
  }
}
```

### 错误响应
```json
{
  "detail": "错误信息"
}
```

## 使用示例

### 从 rule-engine 调用

```java
// ExternalDataService.java
public Map<String, Object> getCreditSystemData(String businessId, String method) {
    String url = "http://localhost:8083/api/credit-system/" + method + 
                 "?business_id=" + businessId;
    
    Map<String, Object> response = restTemplate.getForObject(url, Map.class);
    
    if ("success".equals(response.get("status"))) {
        return (Map<String, Object>) response.get("data");
    }
    
    return new HashMap<>();
}
```

### 从命令行测试

```bash
# 获取额度信息
curl "http://localhost:8083/api/credit-system/get_quota_info?business_id=BIZ20240101001"

# 查询企业信息
curl "http://localhost:8083/api/enterprise-info?identifier=某某科技有限公司"

# 验证身份
curl "http://localhost:8083/api/identity-check?id_number=110101199001011234&name=张三"
```

## 启动服务

### 方式 1: 使用启动脚本
```bash
cd contract-extraction/services/mock-data-sources
./start-api-server.sh
```

### 方式 2: 直接运行
```bash
cd contract-extraction/services/mock-data-sources
source venv/bin/activate
python api_server.py
```

### 方式 3: 使用 uvicorn
```bash
uvicorn api_server:app --host 0.0.0.0 --port 8083 --reload
```

## API 文档

启动服务后，访问：
- **Swagger UI**: http://localhost:8083/docs
- **ReDoc**: http://localhost:8083/redoc
- **OpenAPI JSON**: http://localhost:8083/openapi.json

## 测试

### 运行测试脚本
```bash
./test_api.sh
```

### 手动测试
```bash
# 健康检查
curl http://localhost:8083/health

# 测试信贷系统
curl "http://localhost:8083/api/credit-system/get_quota_info?business_id=BIZ20240101001" | jq

# 测试企业信息
curl "http://localhost:8083/api/enterprise-info?identifier=某某科技有限公司" | jq

# 测试身份核查
curl "http://localhost:8083/api/identity-check?id_number=110101199001011234&name=张三" | jq
```

## 日志

服务运行时会输出详细日志：
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8083 (Press CTRL+C to quit)
INFO:     Getting quota info for business_id: BIZ20240101001
```

## 配置

### 端口配置
默认端口: 8083

修改端口：
```python
# api_server.py
uvicorn.run(app, host="0.0.0.0", port=8083)  # 修改这里
```

### 日志级别
```python
logging.basicConfig(level=logging.INFO)  # 可改为 DEBUG
```

## 优势

1. **双协议支持**: 同时支持 MCP 和 HTTP API
2. **灵活调用**: Dify 可以选择 MCP，rule-engine 可以使用 HTTP
3. **自动文档**: FastAPI 自动生成 API 文档
4. **类型安全**: Pydantic 模型验证
5. **易于测试**: RESTful 设计，易于测试和调试

## 下一步

1. ✅ HTTP API 已实现
2. ✅ 启动脚本已创建
3. ✅ 测试脚本已创建
4. ⏭️ 启动服务并测试
5. ⏭️ 从 rule-engine 调用验证

