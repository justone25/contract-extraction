# 外部数据源集成实现

## 概述

按照方案 A 的架构设计，实现了 rule-engine 通过 HTTP API 调用 mock-data-sources 获取外部数据的功能。

## 架构设计

```
┌──────────────────────────────────────────────────────────────┐
│                      Dify Workflow                           │
│                                                              │
│  可以：                                                       │
│  1. 直接调用 mock-data-sources MCP 获取数据                   │
│  2. 调用 rule-engine MCP 执行规则（内部自动获取外部数据）      │
└────────┬─────────────────────────────────────────┬──────────┘
         │ MCP                                     │ MCP
         │                                         │
    ┌────▼──────┐                            ┌────▼──────┐
    │   Rule    │                            │   Mock    │
    │  Engine   │                            │   Data    │
    │           │                            │  Sources  │
    │ MCP+API   │                            │ MCP+API   │
    └────┬──────┘                            └─────▲─────┘
         │                                         │
         │ HTTP API (内部调用)                      │
         └─────────────────────────────────────────┘
```

## 实现的组件

### 1. ExternalDataService

**位置**: `src/main/java/com/contract/ruleengine/service/ExternalDataService.java`

**功能**:
- 封装所有外部系统的 HTTP API 调用
- 支持信贷系统、企业信息、身份核查三个数据源
- 统一的错误处理和日志记录

**方法**:
```java
// 获取信贷系统数据
Map<String, Object> getCreditSystemData(String businessId, String method)

// 获取企业信息
Map<String, Object> getEnterpriseInfo(String identifier)

// 身份核查
Map<String, Object> checkIdentity(String idNumber, String name)

// 通用外部数据获取
Map<String, Object> getExternalData(String systemName, String method, Map<String, Object> params)
```

### 2. RestTemplateConfig

**位置**: `src/main/java/com/contract/ruleengine/config/RestTemplateConfig.java`

**功能**:
- 配置 RestTemplate Bean
- 设置连接超时（5秒）
- 设置读取超时（10秒）

### 3. RuleExecutionService 更新

**更新内容**:
- 注入 `ExternalDataService`
- 更新 `getDataSourceValue` 方法支持真实外部调用
- 新增 `getRealExternalData` 方法处理外部数据获取

**调用流程**:
```
1. 规则执行 → 2. 识别数据源类型 → 3. 判断测试模式
                                    ↓
                          mock模式 ← → real模式
                             ↓              ↓
                      使用模拟数据    调用 ExternalDataService
                                           ↓
                                    HTTP API 调用
                                           ↓
                                    mock-data-sources
```

## 配置

### application.yml

```yaml
# 外部服务配置
external:
  mock-data-sources:
    base-url: ${MOCK_DATA_SOURCES_URL:http://localhost:8083}
```

### 环境变量

- `MOCK_DATA_SOURCES_URL`: mock-data-sources 服务地址（默认: http://localhost:8083）

## 使用方式

### 测试模式（Mock）

```bash
curl -X POST http://localhost:8082/api/rule-engine/api/rules/R1/test \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST001",
    "extractedFields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    },
    "testMode": "mock"
  }'
```

**行为**: 使用内置的模拟数据，不调用外部服务

### 真实模式（Real）

```bash
curl -X POST http://localhost:8082/api/rule-engine/api/rules/R1/test \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST001",
    "extractedFields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    },
    "testMode": "real"
  }'
```

**行为**: 通过 HTTP API 调用 mock-data-sources 服务获取真实数据

## API 调用示例

### 信贷系统 - 获取额度信息

```
GET http://localhost:8083/api/credit-system/get_quota_info?business_id=TEST001

Response:
{
  "status": "success",
  "data": {
    "quota_usage_amount": 1000000,
    "available_quota": 5000000,
    ...
  }
}
```

### 信贷系统 - 获取定价信息

```
GET http://localhost:8083/api/credit-system/get_pricing_info?business_id=TEST001

Response:
{
  "status": "success",
  "data": {
    "final_rate": 0.045,
    "base_rate": 0.04,
    ...
  }
}
```

### 企业信息查询

```
GET http://localhost:8083/api/enterprise-info?identifier=某某公司

Response:
{
  "status": "success",
  "data": {
    "company_name": "某某公司",
    "credit_code": "91110000XXXXXXXXXX",
    ...
  }
}
```

### 身份核查

```
GET http://localhost:8083/api/identity-check?id_number=110101199001011234&name=张三

Response:
{
  "status": "success",
  "data": {
    "is_valid": true,
    "name_match": true,
    ...
  }
}
```

## 错误处理

### 1. 外部服务不可用

```java
try {
    Map<String, Object> data = externalDataService.getCreditSystemData(...);
} catch (RestClientException e) {
    log.error("Failed to call external service: {}", e.getMessage());
    return new HashMap<>();  // 返回空数据
}
```

### 2. 数据格式错误

```java
if (response != null && "success".equals(response.get("status"))) {
    return (Map<String, Object>) response.get("data");
} else {
    log.warn("External service returned non-success status");
    return new HashMap<>();
}
```

### 3. 超时处理

```java
RestTemplate restTemplate = builder
    .setConnectTimeout(Duration.ofSeconds(5))   // 连接超时
    .setReadTimeout(Duration.ofSeconds(10))     // 读取超时
    .build();
```

## 日志记录

### 调试日志

```
DEBUG - Calling credit system API: http://localhost:8083/api/credit-system/get_quota_info?business_id=TEST001
DEBUG - Credit system data retrieved: {quota_usage_amount=1000000, ...}
```

### 错误日志

```
ERROR - Failed to call credit system API: Connection refused
WARN  - Credit system returned non-success status: {status=error, message=...}
```

## 测试

### 单元测试

```java
@Test
void testGetCreditSystemData() {
    // Mock RestTemplate
    when(restTemplate.getForObject(anyString(), eq(Map.class)))
        .thenReturn(Map.of("status", "success", "data", Map.of("quota_usage_amount", 1000000)));
    
    Map<String, Object> result = externalDataService.getCreditSystemData("TEST001", "get_quota_info");
    
    assertEquals(1000000, result.get("quota_usage_amount"));
}
```

### 集成测试

1. 启动 mock-data-sources 服务
2. 启动 rule-engine 服务
3. 使用 `testMode=real` 调用规则测试端点
4. 验证外部数据正确获取

## 优势

1. **解耦**: Rule-Engine 和 Mock-Data-Sources 保持独立
2. **灵活**: Dify Agent 可以选择直接调用数据源或通过规则引擎
3. **可测试**: 支持 mock 和 real 两种模式
4. **可扩展**: 易于添加新的外部数据源
5. **容错**: 完善的错误处理机制

## 下一步

1. ✅ 外部数据源集成完成
2. ⏭️ 实现具体的规则逻辑（R1-R29）
3. ⏭️ 实现 MCP 接口暴露
4. ⏭️ 端到端测试

