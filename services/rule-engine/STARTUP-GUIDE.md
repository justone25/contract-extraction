# Rule Engine 启动指南

## 前置条件

确保以下服务已启动：
- PostgreSQL 数据库
- Redis（可选）

## 数据库配置

### 方式 1: 使用环境变量（推荐）

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=contract_db
export DB_USER=postgres
export DB_PASSWORD=your_password
```

### 方式 2: 修改 application.yml

编辑 `src/main/resources/application.yml`：

```yaml
spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/contract_db
    username: postgres
    password: your_password
```

## 数据库初始化

应用启动时会自动执行以下操作：

1. **Hibernate 自动创建/更新表结构** (`ddl-auto: update`)
   - 根据 Entity 类自动创建表
   - 自动添加缺失的列
   - 不会删除已存在的列

2. **DatabaseInitializer 执行初始化脚本**
   - 执行 `schema.sql` 创建表（如果不存在）
   - 执行 `data.sql` 插入初始数据（R1, R2, R3）
   - 使用 `ON CONFLICT DO NOTHING` 避免重复插入

## 启动应用

### 方式 1: 使用 Maven

```bash
cd contract-extraction/services/rule-engine
./mvnw clean spring-boot:run
```

### 方式 2: 使用 IDE

在 IDE 中运行 `RuleEngineApplication` 主类

### 方式 3: 打包后运行

```bash
./mvnw clean package
java -jar target/rule-engine-1.0.0.jar
```

## 验证启动

### 1. 检查日志

启动成功后应该看到：

```
Starting database initialization...
Executing SQL script: schema.sql
Executed X statements from schema.sql
Executing SQL script: data.sql
Executed X statements from data.sql
Database initialization completed successfully
...
Loaded 3 rules from database
...
Started RuleEngineApplication in X seconds
```

### 2. 测试 API

```bash
# 获取所有规则
curl http://localhost:8082/api/rule-engine/api/rules

# 获取规则统计
curl http://localhost:8082/api/rule-engine/api/rules/statistics
```

### 3. 检查数据库

```bash
# 连接数据库
psql -U postgres -d contract_db

# 查看规则
SELECT rule_id, rule_name, enabled FROM rules;

# 应该看到 3 条规则：R1, R2, R3
```

## 常见问题

### 问题 1: 数据库连接失败

**错误信息**: `Connection refused` 或 `could not connect to server`

**解决方案**:
1. 确认 PostgreSQL 已启动
2. 检查数据库连接信息（host, port, database, username, password）
3. 确认数据库 `contract_db` 已创建

```bash
# 创建数据库
psql -U postgres -c "CREATE DATABASE contract_db;"
```

### 问题 2: 表已存在错误

**错误信息**: `relation "rules" already exists`

**解决方案**:
这是正常的，脚本使用了 `CREATE TABLE IF NOT EXISTS`，会自动跳过已存在的表。

### 问题 3: 规则数据未加载

**错误信息**: `Loaded 0 rules from database`

**解决方案**:
1. 检查 `data.sql` 是否正确执行
2. 手动查询数据库确认数据是否存在
3. 检查日志中的错误信息

```sql
SELECT COUNT(*) FROM rules;
```

### 问题 4: Hibernate 方言错误

**错误信息**: `No Dialect mapping for JDBC type`

**解决方案**:
确保 `application.yml` 中配置了正确的方言：

```yaml
spring:
  jpa:
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect
```

## 配置说明

### Hibernate DDL 模式

```yaml
spring:
  jpa:
    hibernate:
      ddl-auto: update  # 可选值：
                        # - none: 不做任何操作
                        # - validate: 验证表结构
                        # - update: 更新表结构（推荐开发环境）
                        # - create: 每次启动创建表（会删除数据）
                        # - create-drop: 启动创建，关闭删除
```

**生产环境建议**: 使用 `validate` 或 `none`，通过数据库迁移工具（如 Flyway）管理表结构。

### 数据库连接池

```yaml
spring:
  datasource:
    hikari:
      maximum-pool-size: 10      # 最大连接数
      minimum-idle: 5            # 最小空闲连接数
      connection-timeout: 30000  # 连接超时（毫秒）
```

## 端口配置

默认端口: `8082`

修改端口:

```yaml
server:
  port: 8082
```

或使用环境变量:

```bash
export SERVER_PORT=8082
```

## 上下文路径

默认上下文路径: `/api/rule-engine`

完整 API 地址: `http://localhost:8082/api/rule-engine/api/rules`

修改上下文路径:

```yaml
server:
  servlet:
    context-path: /api/rule-engine
```

## 日志配置

日志文件位置: `logs/rule-engine.log`

修改日志级别:

```yaml
logging:
  level:
    com.contract.ruleengine: DEBUG  # 应用日志
    org.hibernate.SQL: DEBUG        # SQL 日志
```

## Docker 部署

如果使用 Docker Compose:

```yaml
services:
  rule-engine:
    build: ./services/rule-engine
    ports:
      - "8082:8082"
    environment:
      - DB_HOST=postgres
      - DB_PORT=5432
      - DB_NAME=contract_db
      - DB_USER=postgres
      - DB_PASSWORD=postgres
      - REDIS_HOST=redis
      - REDIS_PORT=6379
    depends_on:
      - postgres
      - redis
```

## 下一步

1. 测试 API 功能
2. 添加更多规则
3. 开发 Web 管理界面
4. 配置生产环境

## 相关文档

- [API 测试脚本](./test-rule-api.sh)
- [实施完成报告](../../docs/RULE-ENGINE-DB-IMPLEMENTATION-COMPLETE.md)
- [设计文档](../../docs/DATABASE-DRIVEN-RULE-ENGINE-DESIGN.md)
