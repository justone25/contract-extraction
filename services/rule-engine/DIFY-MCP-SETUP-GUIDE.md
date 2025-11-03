# Dify MCP 配置指南 - Rule Engine

## 问题诊断

如果遇到 "failed to get endpoint URL" 错误，通常是因为：
1. ❌ URL 格式不正确
2. ❌ 协议类型选择不对
3. ❌ 网络连接问题

---

## ✅ 正确的配置方式

### 方案 1：使用 HTTP + JSON-RPC（推荐）

Dify 可能不支持自定义 SSE 端点，请使用标准的 HTTP POST 方式。

#### 配置步骤：

1. **进入 Dify 工作台**
   - 访问：https://cloud.dify.ai/
   - 登录您的账号

2. **添加自定义 API 工具（不是 MCP Server）**
   - 左侧菜单 → **工具**
   - 点击 **创建自定义工具** 或 **API 工具**

3. **配置 API 工具 - run_rules**
   
   ```yaml
   名称: run_rules
   描述: 执行合同校验规则，对提取的字段进行当前场景的规则比对（R1-R20共20条规则）
   
   API 配置:
     方法: POST
     URL: https://rule-engine.ljy.life/api/rule-engine/mcp
     请求体格式: JSON
     
   请求体模板:
   {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "tools/call",
     "params": {
       "name": "run_rules",
       "arguments": {
         "business_id": "{{business_id}}",
         "document_type": "{{document_type}}",
         "extracted_fields": {{extracted_fields}},
         "external_data": {{external_data}},
         "rule_set": {{rule_set}}
       }
     }
   }
   
   参数定义:
     - business_id (string, required): 业务编号
     - document_type (string, optional): 文档类型
     - extracted_fields (object, required): 提取的字段
     - external_data (object, optional): 外部系统数据
     - rule_set (array, optional): 规则ID列表
   ```

4. **配置 API 工具 - get_rule_results**
   
   ```yaml
   名称: get_rule_results
   描述: 查询规则执行结果
   
   API 配置:
     方法: POST
     URL: https://rule-engine.ljy.life/api/rule-engine/mcp
     请求体格式: JSON
     
   请求体模板:
   {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "tools/call",
     "params": {
       "name": "get_rule_results",
       "arguments": {
         "business_id": "{{business_id}}",
         "batch_id": "{{batch_id}}"
       }
     }
   }
   
   参数定义:
     - business_id (string, optional): 业务编号
     - batch_id (string, optional): 批次ID
   ```

---

### 方案 2：使用 Dify 的 MCP Server 功能（如果支持）

如果 Dify 支持标准 MCP 协议，尝试以下配置：

#### 配置信息：

```json
{
  "server_name": "rule-engine",
  "server_url": "https://rule-engine.ljy.life/api/rule-engine/mcp",
  "protocol": "http",
  "transport": "json-rpc"
}
```

**或者简化配置**：

- **服务器名称**: rule-engine
- **端点 URL**: `https://rule-engine.ljy.life/api/rule-engine/mcp`
- **协议**: HTTP / JSON-RPC 2.0
- **认证**: 无（暂时）

---

## 测试连接

### 测试 1：使用 curl 验证端点

```bash
curl -X POST https://rule-engine.ljy.life/api/rule-engine/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list",
    "params": {}
  }'
```

**期望结果**：返回包含 `run_rules` 和 `get_rule_results` 的工具列表

### 测试 2：调用 run_rules

```bash
curl -X POST https://rule-engine.ljy.life/api/rule-engine/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {
      "name": "run_rules",
      "arguments": {
        "business_id": "TEST001",
        "extracted_fields": {
          "loan_amount": 1000000.0,
          "interest_rate": 0.045
        }
      }
    }
  }'
```

---

## 常见问题解决

### Q1: "failed to get endpoint URL"

**原因**: Dify 无法解析 MCP 端点

**解决方案**:
1. ✅ 确认 URL 格式：`https://rule-engine.ljy.life/api/rule-engine/mcp`（不要加 `/sse`）
2. ✅ 使用 HTTP/JSON-RPC 协议，不要选择 SSE
3. ✅ 如果 Dify 不支持 MCP，使用方案 1（自定义 API 工具）

### Q2: CORS 错误

**原因**: 跨域请求被拒绝

**解决方案**: 我们已经配置了 CORS，允许所有来源。如果仍有问题，检查：
```bash
curl -X OPTIONS https://rule-engine.ljy.life/api/rule-engine/mcp \
  -H "Origin: https://cloud.dify.ai" \
  -H "Access-Control-Request-Method: POST"
```

### Q3: 连接超时

**原因**: Rule Engine 服务未运行或 Cloudflare Tunnel 断开

**解决方案**:
1. 检查 Rule Engine 是否运行：`curl http://localhost:8082/api/rule-engine/mcp/health`
2. 检查 Cloudflare Tunnel 是否运行：`ps aux | grep cloudflared`
3. 重启 Tunnel：`cloudflared tunnel run rule-engine`

---

## 推荐配置流程

1. **先在 Dify 中创建 Agent**
   - 工作台 → 创建应用 → Agent
   - 名称：ContractCheckFlow
   - 模型：选择 Qwen 或其他大模型

2. **添加自定义 API 工具（方案 1）**
   - 按照上面的模板配置 `run_rules` 和 `get_rule_results`

3. **配置 Agent 系统提示词**
   - 使用 `DIFY-AGENT-PROMPT.md` 中的提示词

4. **测试 Agent**
   - 发送测试消息：
   ```
   请校验业务编号 TEST001 的借款合同，金额 100万，利率 4.5%
   ```

---

## 验证 MCP 端点状态

运行测试脚本：
```bash
./test-dify-mcp.sh
```

所有测试应该返回 ✅

---

## 联系支持

如果以上方法都无法解决问题：

1. 查看 Dify 官方文档：https://docs.dify.ai/
2. 检查 Dify 是否支持 MCP 协议
3. 考虑使用 Dify 的 **OpenAPI / REST API 工具** 替代 MCP

---

## 当前端点状态

✅ **健康检查**: https://rule-engine.ljy.life/api/rule-engine/mcp/health

✅ **MCP 端点**: https://rule-engine.ljy.life/api/rule-engine/mcp

✅ **CORS**: 已配置，允许 cloud.dify.ai

✅ **可用工具**:
- `run_rules` - 执行规则校验
- `get_rule_results` - 查询结果

