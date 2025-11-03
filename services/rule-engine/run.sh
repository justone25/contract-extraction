#!/bin/bash

# 规则引擎服务启动脚本
# 使用 application.yml 中的默认配置，无需设置环境变量

set -e

echo "========================================="
echo "启动规则引擎服务"
echo "========================================="

# 检查 Java 版本
if ! command -v java &> /dev/null; then
    echo "错误: 未找到 Java"
    echo "请安装 Java 17 或更高版本"
    exit 1
fi

JAVA_VERSION=$(java -version 2>&1 | awk -F '"' '/version/ {print $2}' | cut -d'.' -f1)
if [ "$JAVA_VERSION" -lt 17 ]; then
    echo "错误: Java 版本过低"
    echo "当前版本: $JAVA_VERSION"
    echo "需要版本: 17 或更高"
    exit 1
fi

echo "Java 版本: $(java -version 2>&1 | head -n 1)"
echo ""

# 检查 Maven
if ! command -v mvn &> /dev/null; then
    echo "错误: 未找到 Maven"
    echo "请安装 Maven 3.6 或更高版本"
    exit 1
fi

echo "Maven 版本: $(mvn -version | head -n 1)"
echo ""

# 编译项目
echo "编译项目..."
mvn clean package -DskipTests
echo "✓ 编译完成"
echo ""

# 启动服务
echo "启动服务..."
echo "服务地址: http://localhost:8082/api/rule-engine"
echo "MCP SSE 端点: http://localhost:8082/api/rule-engine/mcp/sse"
echo "健康检查: http://localhost:8082/api/rule-engine/mcp/health"
echo ""
echo "注意: 使用 application.yml 中的默认数据库配置"
echo "      如需自定义配置，请设置环境变量或修改 application.yml"
echo ""

java -jar target/rule-engine-1.0.0.jar
