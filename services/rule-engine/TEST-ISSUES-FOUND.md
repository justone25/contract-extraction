# 测试脚本发现的问题

## 测试日期
2025-10-30

## 发现的问题

### ✅ 问题 1: 中文 Unicode 转义
**状态**: 已修复

**问题**: API 返回的中文被转义成 `\u501f\u6b3e\u5408\`

**解决方案**:
- 添加 `JacksonConfig` 配置类
- 禁用 `ESCAPE_NON_ASCII` 特性

**验证**: 测试输出显示中文正常显示

---

### ⚠️ 问题 2: data_sources 数据重复
**状态**: 已修复（待验证）

**问题**: 每个规则的 `data_sources` 数组中有大量重复数据（每个数据源重复 6 次）

**原因**: 
- JPA `@OneToMany` 使用 `EAGER` 加载
- `@JoinColumn` 配置导致 N+1 查询问题

**解决方案**:
1. 将 `FetchType.EAGER` 改为 `FetchType.LAZY`
2. 在 `RuleService.loadRulesFromDatabase()` 中添加 `@Transactional` 并强制加载数据源
3. 添加 `getUniqueDataSources()` 方法去重

**需要验证**: 重启服务后检查 API 返回

---

### ❌ 问题 3: 规则测试端点不存在
**状态**: 未实现

**问题**: `/api/rules/{id}/test` 返回 404

**影响**: 无法测试规则执行

**解决方案**: 需要实现规则测试端点

**实现建议**:
```java
@PostMapping("/{ruleId}/test")
public ResponseEntity<RuleExecutionResult> testRule(
        @PathVariable String ruleId,
        @RequestBody Map<String, Object> testData) {
    // 实现规则测试逻辑
}
```

---

### ❌ 问题 4: Actuator 健康检查端点不存在
**状态**: 未配置

**问题**: `/actuator/health` 返回 404

**解决方案**: 添加 Spring Boot Actuator 依赖

**步骤**:
1. 在 `pom.xml` 中添加依赖:
```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

2. 在 `application.yml` 中配置:
```yaml
management:
  endpoints:
    web:
      exposure:
        include: health,info
  endpoint:
    health:
      show-details: when-authorized
```

---

### ℹ️ 问题 5: psql 命令不可用
**状态**: 环境问题

**问题**: `test-rules.sh` 中的 `psql` 命令找不到

**原因**: macOS 环境中没有安装 PostgreSQL 客户端工具

**解决方案**: 使用 Docker 命令替代
```bash
docker exec -it contract-postgres psql -U postgres -d contract_db -c "SELECT ..."
```

**已更新**: `verify-rules.sh` 已使用 Docker 命令

---

## 优先级修复顺序

1. **高优先级**: 
   - ✅ 中文显示问题（已修复）
   - ⚠️ data_sources 重复问题（已修复，待验证）

2. **中优先级**:
   - ❌ 添加 Actuator 健康检查
   - ❌ 实现规则测试端点

3. **低优先级**:
   - ℹ️ 更新测试脚本使用 Docker 命令

---

## 下一步行动

### 立即执行
1. 重新编译和启动服务
2. 验证 data_sources 重复问题是否解决
3. 添加 Actuator 依赖

### 后续开发
1. 实现规则测试端点
2. 实现规则执行引擎
3. 集成外部数据源（MCP）

---

## 测试命令

### 验证 data_sources 修复
```bash
curl -s http://localhost:8082/api/rule-engine/api/rules/R1 | python3 -m json.tool | grep -A 5 "data_sources"
```

### 验证中文显示
```bash
curl -s http://localhost:8082/api/rule-engine/api/rules/R1 | python3 -m json.tool | grep "rule_name"
```

### 测试健康检查（添加 Actuator 后）
```bash
curl http://localhost:8082/api/rule-engine/actuator/health
```
