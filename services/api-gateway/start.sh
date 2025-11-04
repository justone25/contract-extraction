#!/bin/bash

# API Gateway Service 启动脚本

set -e

# 获取脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，正在创建..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖（如果需要）
if [ ! -f "venv/.installed" ]; then
    echo "正在安装依赖..."
    pip install -r requirements.txt
    touch venv/.installed
fi

# 加载环境变量
if [ -f "../../config/development.env" ]; then
    echo "加载环境变量..."
    export $(cat ../../config/development.env | grep -v '^#' | xargs)
fi

# 启动服务
echo "启动 API Gateway 服务..."
echo "端口: ${API_GATEWAY_PORT:-8000}"
echo ""

python main.py

