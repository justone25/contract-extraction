# 数据库自动初始化配置总结

## 实现方案

采用 **Hibernate + CommandLineRunner** 组合方案，确保数据库表和初始数据自动创建。

## 配置文件

### 1. application.yml

```yaml
spring:
  jpa:
    hibernate:
      ddl-auto: update  # Hibernate 自动创建/更新表结构
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect
```

**说明**:
- `ddl-auto: update` - Hibernate 会根据 Entity 类自动创建表，如果表已存在则更新结构
- 不会删除已存在的列，只会添加新列
- 适合开发环境，生产环境建议使用 `validate`

### 2. schema.sql

位置: `src/main/resources/schema.sql`

内容: 规则引擎的 4 张表结构
- rules
- rule_data_sources
- rule_change_log
- rule_execution_stats

使用 `CREATE TABLE IF NOT EXISTS` 避免重复创建。

### 3. data.sql

位置: `src/main/resources/data.sql`

内容: 初始规则数据（R1, R2, R3）

使用 `ON CONFLICT DO NOTHING` 避免重复插入。

### 4. DatabaseInitializer.java

位置: `src/main/java/com/contract/ruleengine/config/DatabaseInitializer.java`

功能:
- 实现 `CommandLineRunner` 接口
- 在应用启动后执行 SQL 脚本
- 自动执行 schema.sql 和 data.sql
- 忽略已存在的对象错误

## 初始化流程

```
应用启动
    ↓
Hibernate 初始化
    ↓
根据 Entity 创建/更新表结构
    ↓
DatabaseInitializer 执行
    ↓
执行 schema.sql（补充 Hibernate 未创建的对象）
    ↓
执行 data.sql（插入初始数据）
    ↓
RuleService @PostConstruct
    ↓
从数据库加载规则到缓存
    ↓
应用就绪
```

## 优势

1. **自动化** - 无需手动执行 SQL 脚本
2. **幂等性** - 多次启动不会重复创建或插入
3. **灵活性** - 支持 Hibernate 和 SQL 脚本两种方式
4. **容错性** - 忽略已存在的对象，不会因重复创建而失败

## 使用方法

### 开发环境

直接启动应用即可：

```bash
./mvnw spring-boot:run
```

或使用启动脚本：

```bash
./start.sh
```

### 生产环境

建议修改配置：

```yaml
spring:
  jpa:
    hibernate:
      ddl-auto: validate  # 只验证，不自动修改表结构
```

然后使用数据库迁移工具（如 Flyway）管理表结构变更。

## 验证

### 1. 检查日志

```
Starting database initialization...
Executing SQL script: schema.sql
Executed X statements from schema.sql
Executing SQL script: data.sql
Executed X statements from data.sql
Database initialization completed successfully
...
Loaded 3 rules from database
```

### 2. 查询数据库

```sql
-- 查看表
\dt

-- 查看规则
SELECT rule_id, rule_name, enabled FROM rules;

-- 应该看到 3 条规则：R1, R2, R3
```

### 3. 测试 API

```bash
curl http://localhost:8082/api/rule-engine/api/rules
```

## 环境变量

```bash
# 数据库配置
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=contract_db
export DB_USER=postgres
export DB_PASSWORD=your_password

# 服务配置
export SERVER_PORT=8082
```

## 文件清单

```
src/main/resources/
├── application.yml          # Spring Boot 配置
├── schema.sql              # 表结构脚本
└── data.sql                # 初始数据脚本

src/main/java/.../config/
└── DatabaseInitializer.java # 数据库初始化器

根目录/
├── start.sh                # 启动脚本
└── STARTUP-GUIDE.md        # 启动指南
```

## 常见问题

### Q1: 表结构不匹配

**问题**: Entity 类和数据库表结构不一致

**解决**: 
- 开发环境: 使用 `ddl-auto: update` 自动更新
- 生产环境: 使用数据库迁移工具

### Q2: 数据重复插入

**问题**: 每次启动都插入数据

**解决**: 
- 使用 `ON CONFLICT DO NOTHING`
- 或在 data.sql 中添加 `WHERE NOT EXISTS` 检查

### Q3: 初始化失败

**问题**: SQL 脚本执行失败

**解决**:
- 检查日志中的错误信息
- 确认数据库连接正常
- 手动执行 SQL 脚本测试

## 下一步

1. ✅ 数据库自动初始化 - 已完成
2. ⏭️ 启动应用测试
3. ⏭️ 添加更多规则
4. ⏭️ 开发 Web 管理界面

## 相关文档

- [启动指南](./STARTUP-GUIDE.md)
- [API 测试](./test-rule-api.sh)
- [实施报告](../../docs/RULE-ENGINE-DB-IMPLEMENTATION-COMPLETE.md)
