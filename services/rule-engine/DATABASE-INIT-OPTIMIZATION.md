# 数据库初始化优化

## 问题
之前的实现每次应用启动都会执行数据库初始化脚本，这不够优雅且可能导致：
- 不必要的数据库操作
- 启动时间变长
- 可能的数据重复或冲突

## 解决方案

### 1. 智能检测
现在 `DatabaseInitializer` 会在执行脚本前检查数据库是否已初始化：

```java
private boolean isDatabaseInitialized() {
    // 检查 rules 表是否存在
    // 检查是否有数据
    return ruleCount > 0;
}
```

### 2. 配置开关
添加了配置项，允许用户控制是否启用自动初始化：

```yaml
app:
  database:
    auto-init: true  # 默认启用
```

### 3. 执行逻辑

```
启动应用
    ↓
检查 auto-init 配置
    ↓ (enabled)
检查数据库是否已初始化
    ↓ (未初始化)
执行 schema.sql
    ↓
执行 data.sql
    ↓
完成
```

## 使用场景

### 开发环境
```yaml
app:
  database:
    auto-init: true  # 启用自动初始化，方便开发
```

### 生产环境
```yaml
app:
  database:
    auto-init: false  # 禁用自动初始化，使用专门的数据库迁移工具
```

## 优势

1. **智能判断**: 只在必要时执行初始化
2. **快速启动**: 避免重复执行脚本
3. **灵活控制**: 可通过配置开关控制
4. **安全可靠**: 不会覆盖已有数据

## 日志输出

### 首次启动
```
Database not initialized, starting initialization...
Executing SQL script: schema.sql
Executed 6 statements from schema.sql
Executing SQL script: data.sql
Executed 6 statements from data.sql
Database initialization completed successfully
```

### 后续启动
```
Database already initialized, skipping initialization scripts
```

### 禁用自动初始化
```
Database auto-initialization is disabled
```

## 手动初始化

如果禁用了自动初始化，可以手动执行：

```bash
# 方式 1: 使用 Docker
docker exec -i contract-postgres psql -U postgres -d contract_db < src/main/resources/schema.sql
docker exec -i contract-postgres psql -U postgres -d contract_db < src/main/resources/data.sql

# 方式 2: 使用 psql 命令
psql -h localhost -U postgres -d contract_db -f src/main/resources/schema.sql
psql -h localhost -U postgres -d contract_db -f src/main/resources/data.sql

# 方式 3: 使用数据库迁移工具（推荐生产环境）
# Flyway, Liquibase 等
```

## 数据库迁移工具集成（可选）

对于生产环境，建议使用专业的数据库迁移工具：

### Flyway
```xml
<dependency>
    <groupId>org.flywaydb</groupId>
    <artifactId>flyway-core</artifactId>
</dependency>
```

```yaml
spring:
  flyway:
    enabled: true
    locations: classpath:db/migration
```

### Liquibase
```xml
<dependency>
    <groupId>org.liquibase</groupId>
    <artifactId>liquibase-core</artifactId>
</dependency>
```

```yaml
spring:
  liquibase:
    enabled: true
    change-log: classpath:db/changelog/db.changelog-master.yaml
```

## 注意事项

1. **首次部署**: 确保 `auto-init: true` 或手动执行初始化脚本
2. **数据迁移**: 如果需要修改表结构，建议使用迁移工具而不是修改初始化脚本
3. **数据备份**: 在生产环境修改数据库前务必备份
4. **幂等性**: 初始化脚本使用了 `ON CONFLICT DO NOTHING` 确保幂等性

## 测试

### 测试首次初始化
```bash
# 1. 清空数据库
docker exec -it contract-postgres psql -U postgres -d contract_db -c "DROP TABLE IF EXISTS rules CASCADE;"

# 2. 启动应用
./start.sh

# 3. 检查日志
# 应该看到 "Database not initialized, starting initialization..."
```

### 测试跳过初始化
```bash
# 1. 确保数据库已有数据
# 2. 重启应用
./start.sh

# 3. 检查日志
# 应该看到 "Database already initialized, skipping initialization scripts"
```

### 测试禁用初始化
```bash
# 1. 修改配置
# app.database.auto-init: false

# 2. 启动应用
./start.sh

# 3. 检查日志
# 应该看到 "Database auto-initialization is disabled"
```
