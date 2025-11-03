# 规则执行聚合功能快速开始

## 功能概述

规则执行聚合功能允许批量执行规则并跟踪执行历史，提供完整的审计追踪。

## 快速验证

### 1. 编译和测试

```bash
# 验证编译和测试
./verify-compilation.sh
```

### 2. 启动服务

```bash
# 确保数据库和 Redis 已启动
cd ../..
./start-infrastructure.sh

# 启动规则引擎
cd services/rule-engine
./start.sh
```

### 3. 运行功能测试

```bash
# 测试聚合功能
./test-aggregation.sh
```

## API 端点

### 批量执行规则

```bash
POST /api/rule-execution/batch
Content-Type: application/json

{
  "businessId": "CONTRACT_001",
  "businessType": "purchase",
  "inputData": {
    "contractAmount": 5000000,
    "contractType": "purchase",
    "partyAName": "公司A",
    "partyBName": "公司B"
  },
  "ruleIds": ["R1", "R2", "R3"],
  "executedBy": "user123"
}
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "batchId": "BATCH_1234567890_abcd1234",
    "businessId": "CONTRACT_001",
    "totalRules": 3,
    "passedRules": 2,
    "warningRules": 0,
    "errorRules": 1,
    "executionStatus": "completed",
    "startTime": "2024-01-15T10:00:00",
    "endTime": "2024-01-15T10:00:05",
    "durationMs": 5000,
    "results": [...]
  }
}
```

### 查询批次结果

```bash
GET /api/rule-execution/batch/{batchId}
```

### 查询业务对象执行历史

```bash
GET /api/rule-execution/business/{businessId}
```

### 查询规则执行历史

```bash
GET /api/rule-execution/rule/{ruleId}?limit=10
```

### 查询执行统计

```bash
GET /api/rule-execution/summary?businessId={businessId}&startDate=2024-01-01&endDate=2024-01-31
```

## 数据库表

### rule_execution_batch
存储批次执行信息
- batch_id: 批次唯一标识
- business_id: 业务对象ID
- total_rules: 总规则数
- passed_rules: 通过规则数
- warning_rules: 警告规则数
- error_rules: 错误规则数
- execution_status: 执行状态
- duration_ms: 执行耗时

### rule_execution_result
存储每个规则的执行结果
- batch_id: 关联批次
- rule_id: 规则ID
- business_id: 业务对象ID
- passed: 是否通过
- input_data: 输入数据（JSONB）
- data_source_values: 数据源值（JSONB）
- execution_steps: 执行步骤（JSONB）

### rule_audit_log
审计日志
- batch_id: 关联批次
- action: 操作类型
- action_type: 操作级别（info/warning/error）
- details: 详细信息（JSONB）

## 使用场景

### 场景1: 合同审批前批量校验

```bash
# 在合同审批前，执行所有相关规则
curl -X POST http://localhost:8081/api/rule-execution/batch \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "CONTRACT_20240115_001",
    "businessType": "purchase",
    "inputData": {
      "contractAmount": 5000000,
      "contractType": "purchase",
      "partyAName": "采购方公司",
      "partyBName": "供应商公司",
      "signDate": "2024-01-15"
    },
    "executedBy": "approver_zhang"
  }'
```

### 场景2: 查看合同的所有校验历史

```bash
# 查看某个合同的所有历史校验记录
curl http://localhost:8081/api/rule-execution/business/CONTRACT_20240115_001
```

### 场景3: 分析规则执行情况

```bash
# 查看某个规则的执行统计
curl http://localhost:8081/api/rule-execution/rule/R1?limit=100
```

## 监控和排查

### 查看审计日志

```sql
-- 查询最近的审计日志
SELECT * FROM rule_audit_log 
ORDER BY created_at DESC 
LIMIT 100;

-- 查询失败的执行
SELECT * FROM rule_audit_log 
WHERE action_type = 'error' 
ORDER BY created_at DESC;
```

### 查看执行统计

```sql
-- 查询批次统计
SELECT 
  execution_status,
  COUNT(*) as count,
  AVG(duration_ms) as avg_duration,
  MAX(duration_ms) as max_duration
FROM rule_execution_batch
GROUP BY execution_status;

-- 查询规则通过率
SELECT 
  rule_id,
  COUNT(*) as total,
  SUM(CASE WHEN passed THEN 1 ELSE 0 END) as passed_count,
  ROUND(100.0 * SUM(CASE WHEN passed THEN 1 ELSE 0 END) / COUNT(*), 2) as pass_rate
FROM rule_execution_result
GROUP BY rule_id
ORDER BY pass_rate;
```

## 性能优化建议

1. **批量大小**: 建议每批不超过 50 个规则
2. **并发控制**: 使用连接池控制并发数
3. **索引优化**: 在 business_id, batch_id, rule_id 上建立索引
4. **数据归档**: 定期归档历史数据（建议保留 3-6 个月）

## 故障排查

### 问题1: 执行超时
- 检查规则复杂度
- 检查外部数据源响应时间
- 增加超时配置

### 问题2: 内存溢出
- 减少批量大小
- 检查 JSONB 数据大小
- 增加 JVM 堆内存

### 问题3: 数据库连接耗尽
- 检查连接池配置
- 确保事务正确提交
- 检查是否有连接泄漏

## 相关文档

- [完整实现文档](../../docs/TASK-5.11-FINAL-SUMMARY.md)
- [编译修复文档](../../docs/TASK-5.11-COMPILATION-FIX.md)
- [数据库设计](../../database/create-execution-result-tables.sql)
