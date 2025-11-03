#!/bin/bash

# Rule Engine 启动脚本

echo "========================================="
echo "Rule Engine 启动脚本"
echo "========================================="

# 检查 Java 版本
echo -e "\n检查 Java 版本..."
if ! command -v java &> /dev/null; then
    echo "错误: 未找到 Java，请先安装 Java 17+"
    exit 1
fi

java_version=$(java -version 2>&1 | awk -F '"' '/version/ {print $2}' | cut -d'.' -f1)
if [ "$java_version" -lt 17 ]; then
    echo "错误: Java 版本过低，需要 Java 17+，当前版本: $java_version"
    exit 1
fi
echo "Java 版本: OK"

# 检查 PostgreSQL 连接
echo -e "\n检查数据库连接..."
DB_HOST=${DB_HOST:-localhost}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${DB_NAME:-contract_db}
DB_USER=${DB_USER:-postgres}

if command -v pg_isready &> /dev/null; then
    if pg_isready -h $DB_HOST -p $DB_PORT -U $DB_USER &> /dev/null; then
        echo "数据库连接: OK"
    else
        echo "警告: 无法连接到数据库 $DB_HOST:$DB_PORT"
        echo "请确保 PostgreSQL 已启动"
    fi
else
    echo "提示: 未安装 pg_isready，跳过数据库检查"
fi

# 设置环境变量
echo -e "\n配置环境变量..."
export DB_HOST=${DB_HOST:-localhost}
export DB_PORT=${DB_PORT:-5432}
export DB_NAME=${DB_NAME:-contract_db}
export DB_USER=${DB_USER:-postgres}
export DB_PASSWORD=${DB_PASSWORD:-postgres123}
export SERVER_PORT=${SERVER_PORT:-8082}

echo "数据库: $DB_HOST:$DB_PORT/$DB_NAME"
echo "用户: $DB_USER"
echo "密码: ${DB_PASSWORD:0:3}***"
echo "端口: $SERVER_PORT"

# 检查 Maven
echo -e "\n检查 Maven..."
if ! command -v mvn &> /dev/null; then
    echo "错误: 未找到 Maven，请先安装 Maven"
    exit 1
fi
echo "Maven: OK"

# 编译项目
echo -e "\n编译项目..."
mvn clean package -DskipTests

if [ $? -ne 0 ]; then
    echo "错误: 编译失败"
    exit 1
fi

# 启动应用
echo -e "\n启动应用..."
echo "========================================="
java -jar target/rule-engine-1.0.0.jar

