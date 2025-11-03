# 规则引擎服务 (Rule Engine)

## 概述

规则引擎服务是合同校验系统的核心组件，负责执行 29 条合同校验规则，验证合同数据的一致性和合规性。

## 技术栈

- **Java 17**
- **Spring Boot 3.2.0**
- **Spring Data JPA** - 数据库访问
- **Spring Data Redis** - 缓存
- **PostgreSQL** - 关系数据库
- **Redis** - 缓存和会话存储
- **Jackson** - JSON/YAML 处理
- **Lombok** - 简化代码
- **JUnit 5** - 单元测试

## 项目结构

```
rule-engine/
├── src/
│   ├── main/
│   │   ├── java/com/contract/ruleengine/
│   │   │   ├── RuleEngineApplication.java    # 主应用类
│   │   │   ├── config/                        # 配置类
│   │   │   │   ├── DatabaseConfig.java       # 数据库配置
│   │   │   │   └── RedisConfig.java          # Redis 配置
│   │   │   └── mcp/                           # MCP 协议
│   │   │       ├── MCPController.java         # MCP 控制器
│   │   │       ├── MCPService.java            # MCP 服务
│   │   │       ├── MCPRequest.java            # MCP 请求
│   │   │       ├── MCPResponse.java           # MCP 响应
│   │   │       └── MCPError.java              # MCP 错误
│   │   └── resources/
│   │       ├── application.yml                # 主配置文件
│   │       └── application-dev.yml            # 开发环境配置
│   └── test/
│       └── java/com/contract/ruleengine/
│           ├── RuleEngineApplicationTests.java
│           └── mcp/
│               └── MCPServiceTest.java
├── pom.xml                                    # Maven 配置
├── run.sh                                     # 启动脚本
├── test.sh                                    # 测试脚本
└── README.md                                  # 本文件
```

## 功能特性

### 1. MCP 协议支持

实现了完整的 JSON-RPC 2.0 协议：
- `tools/list` - 列出可用工具 ✅
- `tools/call` - 调用工具 ✅

**暴露的 MCP 工具：**
- `run_rules` - 执行合同校验规则，对提取的字段进行29条规则比对
- `get_rule_results` - 根据批次ID或业务编号查询规则执行结果

详见：[TASK-5.12-COMPLETION.md](./TASK-5.12-COMPLETION.md)

### 2. 数据库集成

- PostgreSQL 连接配置
- JPA 实体管理
- 事务管理
- 审计功能

### 3. Redis 缓存

- 规则配置缓存
- 查询结果缓存
- 分布式会话

### 4. 错误处理

- 标准 MCP 错误码
- 详细错误信息
- 异常日志记录

## 配置说明

### 环境变量

```bash
# 数据库配置
DB_HOST=localhost
DB_PORT=5432
DB_NAME=contract_db
DB_USER=contract_user
DB_PASSWORD=contract_pass

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=

# 服务器配置
SERVER_PORT=8082
```

### 配置文件

主配置文件：`src/main/resources/application.yml`
开发环境：`src/main/resources/application-dev.yml`

## 使用方法

### 1. 环境准备

确保已安装：
- Java 17 或更高版本
- Maven 3.6 或更高版本
- PostgreSQL 数据库
- Redis 服务

### 2. 启动基础设施

```bash
# 启动 PostgreSQL 和 Redis
cd ../../
bash start-infrastructure.sh
```

### 3. 编译项目

```bash
mvn clean package
```

### 4. 运行测试

```bash
# 使用脚本
bash test.sh

# 或使用 Maven
mvn test
```

### 5. 启动服务

```bash
# 使用脚本
bash run.sh

# 或使用 Maven
mvn spring-boot:run -Dspring-boot.run.profiles=dev

# 或使用 JAR
java -jar target/rule-engine-1.0.0.jar --spring.profiles.active=dev
```

### 6. 验证服务

```bash
# 健康检查
curl http://localhost:8082/api/rule-engine/mcp/health

# 测试 MCP 请求
curl -X POST http://localhost:8082/api/rule-engine/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/list",
    "id": 1
  }'
```

## API 接口

### MCP 端点

**POST** `/api/rule-engine/mcp`

请求格式（JSON-RPC 2.0）：
```json
{
  "jsonrpc": "2.0",
  "method": "tools/list",
  "params": {},
  "id": 1
}
```

响应格式：
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": []
  }
}
```

错误响应：
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": -32601,
    "message": "Method not found: invalid_method"
  }
}
```

### 健康检查

**GET** `/api/rule-engine/mcp/health`

响应：`OK`

## 测试

### 单元测试

```bash
mvn test
```

测试覆盖：
- ✅ 应用上下文加载
- ✅ MCP 协议处理
- ✅ 工具列表查询
- ✅ 工具调用
- ✅ 错误处理

### 测试结果

```
Tests run: 6, Failures: 0, Errors: 0, Skipped: 0
BUILD SUCCESS
```

## 开发指南

### 添加新的 MCP 工具

1. 在 `MCPService` 中添加处理方法
2. 在 `handleRequest` 中添加路由
3. 编写单元测试

### 添加新的规则

1. 创建规则配置文件（YAML）
2. 实现规则执行器
3. 注册到规则引擎
4. 编写测试用例

## 日志

日志文件位置：`logs/rule-engine.log`

日志级别：
- `root`: INFO
- `com.contract.ruleengine`: DEBUG
- `org.springframework.web`: INFO
- `org.hibernate.SQL`: DEBUG

## 性能优化

1. **数据库连接池**
   - HikariCP 配置
   - 最大连接数：10
   - 最小空闲连接：5

2. **Redis 缓存**
   - 规则配置缓存（1小时）
   - 查询结果缓存
   - 连接池配置

3. **JPA 优化**
   - 批量插入/更新
   - 延迟加载
   - 查询优化

## 故障排查

### 数据库连接失败

检查：
1. PostgreSQL 是否运行
2. 数据库配置是否正确
3. 网络连接是否正常

### Redis 连接失败

检查：
1. Redis 是否运行
2. Redis 配置是否正确
3. 防火墙设置

### 端口冲突

修改 `application.yml` 中的 `server.port`

## 后续开发

- [x] 实现规则配置加载器 ✅
- [x] 实现规则执行框架 ✅
- [x] 实现 29 条校验规则 ✅
- [x] 添加规则缓存机制 ✅
- [x] 实现规则并发执行 ✅
- [x] 完善 MCP 工具接口 ✅
- [ ] 添加性能监控
- [ ] 完善错误处理

## 许可证

Copyright © 2024 Contract Extraction System
