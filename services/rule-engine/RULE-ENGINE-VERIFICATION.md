# 规则引擎验证指南

## 验证步骤

### 1. 检查数据库中的规则

```bash
docker exec -it contract-postgres psql -U postgres -d contract_db -c "
SELECT rule_id, rule_name, enabled, priority FROM rules ORDER BY priority;
"
```

预期输出：
```
 rule_id |   rule_name    | enabled | priority 
---------+----------------+---------+----------
 R1      | 金额一致性校验 | t       |        1
 R2      | 利率校验       | t       |        2
 R3      | 期限校验       | t       |        3
```

### 2. 通过 API 获取规则

```bash
# 获取所有规则
curl -s http://localhost:8082/api/rule-engine/api/rules | python3 -m json.tool

# 获取特定规则
curl -s http://localhost:8082/api/rule-engine/api/rules/R1 | python3 -m json.tool

# 获取启用的规则
curl -s http://localhost:8082/api/rule-engine/api/rules/enabled | python3 -m json.tool
```

### 3. 重新加载规则（从数据库刷新缓存）

```bash
curl -s -X POST http://localhost:8082/api/rule-engine/api/rules/reload \
  -H "X-User-Id: admin" | python3 -m json.tool
```

预期输出：
```json
{
    "enabled_rules": 3,
    "total_rules": 3,
    "message": "Rules reloaded successfully",
    "reloaded_by": "admin"
}
```

### 4. 测试规则执行

#### 测试 R1 - 金额一致性校验（通过场景）

```bash
curl -s -X POST http://localhost:8082/api/rule-engine/api/rules/R1/test \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST001",
    "extractedFields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    }
  }' | python3 -m json.tool
```

#### 测试 R1 - 金额一致性校验（失败场景）

```bash
curl -s -X POST http://localhost:8082/api/rule-engine/api/rules/R1/test \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST002",
    "extractedFields": {
      "loan_amount": 1000000,
      "voucher_amount": 900000
    }
  }' | python3 -m json.tool
```

### 5. 管理规则

#### 启用规则

```bash
curl -s -X POST http://localhost:8082/api/rule-engine/api/rules/R1/enable \
  -H "X-User-Id: admin" | python3 -m json.tool
```

#### 禁用规则

```bash
curl -s -X POST http://localhost:8082/api/rule-engine/api/rules/R1/disable \
  -H "X-User-Id: admin" | python3 -m json.tool
```

#### 创建新规则

```bash
curl -s -X POST http://localhost:8082/api/rule-engine/api/rules \
  -H "Content-Type: application/json" \
  -H "X-User-Id: admin" \
  -d '{
    "rule_id": "R4",
    "rule_name": "测试规则",
    "description": "这是一个测试规则",
    "priority": 10,
    "severity": "warning",
    "enabled": true,
    "validation_logic": "#field1 > 0",
    "error_message": "字段值必须大于0",
    "remedy_suggestion": "请检查字段值",
    "data_sources": [
      {
        "source_type": "contract",
        "field_name": "test_field",
        "alias": "field1",
        "sort_order": 1
      }
    ]
  }' | python3 -m json.tool
```

### 6. 查看规则统计

```bash
curl -s http://localhost:8082/api/rule-engine/api/rules/statistics | python3 -m json.tool
```

## API 端点总结

### 数据库驱动的规则引擎（推荐使用）

- **Base URL**: `http://localhost:8082/api/rule-engine/api/rules`
- **数据源**: PostgreSQL 数据库
- **特点**: 支持动态管理、CRUD 操作、变更日志

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/rules` | 获取所有规则 |
| GET | `/api/rules/enabled` | 获取启用的规则 |
| GET | `/api/rules/{ruleId}` | 获取特定规则 |
| POST | `/api/rules` | 创建新规则 |
| PUT | `/api/rules/{ruleId}` | 更新规则 |
| DELETE | `/api/rules/{ruleId}` | 删除规则 |
| POST | `/api/rules/{ruleId}/enable` | 启用规则 |
| POST | `/api/rules/{ruleId}/disable` | 禁用规则 |
| POST | `/api/rules/reload` | 重新加载规则 |
| GET | `/api/rules/statistics` | 获取规则统计 |
| GET | `/api/rules/{ruleId}/history` | 获取规则变更历史 |

### YAML 文件驱动的规则引擎（已禁用）

- **Base URL**: `http://localhost:8082/api/rule-engine/rules`
- **数据源**: YAML 配置文件
- **状态**: 已禁用 `@PostConstruct`，不再自动加载

## 验证脚本

### 快速验证脚本

```bash
./verify-rules.sh
```

### 完整测试脚本

```bash
./test-rules.sh
```

## 常见问题

### Q: API 返回空数组？

A: 规则可能还没有加载到缓存。执行以下步骤：

1. 检查数据库中是否有规则数据
2. 调用 reload API 重新加载规则
3. 如果数据库为空，手动执行数据初始化脚本

```bash
docker exec -i contract-postgres psql -U postgres -d contract_db < src/main/resources/data.sql
curl -X POST http://localhost:8082/api/rule-engine/api/rules/reload -H "X-User-Id: admin"
```

### Q: 如何添加新规则？

A: 有两种方式：

1. **通过 API**（推荐）：使用 POST `/api/rules` 端点
2. **通过数据库**：在 `data.sql` 中添加 INSERT 语句，然后重新加载

### Q: 规则修改后如何生效？

A: 规则修改后会自动更新缓存。如果需要手动刷新，调用 reload API。

### Q: 如何查看规则执行历史？

A: 使用 GET `/api/rules/{ruleId}/history` 端点查看规则的变更历史。

## 验证成功标志

✅ 数据库中有 3 条规则（R1, R2, R3）
✅ API 返回规则列表
✅ 可以通过 API 获取单个规则详情
✅ reload API 返回成功消息
✅ 规则测试端点可以执行规则验证

## 下一步

1. 实现规则执行引擎
2. 集成外部数据源（信贷系统 MCP）
3. 实现规则测试功能
4. 开发 Web 管理界面
