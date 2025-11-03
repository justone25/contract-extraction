#!/bin/bash

# Mock Data Sources API Server 启动脚本

echo "========================================="
echo "Mock Data Sources API Server"
echo "========================================="
echo ""

# 加载环境变量函数（正确处理注释和行内注释）
load_env_file() {
    local env_file=$1
    if [ -f "$env_file" ]; then
        while IFS= read -r line; do
            # 移除行首行尾空白
            line=$(echo "$line" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
            # 跳过空行和注释行
            if [[ -z "$line" || "$line" =~ ^# ]]; then
                continue
            fi
            # 移除行内注释（保留 # 之前的部分）
            line=$(echo "$line" | sed 's/[[:space:]]*#.*$//')
            # 如果有等号，导出变量
            if [[ "$line" =~ = ]]; then
                export "$line" 2>/dev/null || true
            fi
        done < "$env_file"
    fi
}

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，正在创建..."
    ./setup-venv.sh
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 加载环境变量
if [ -f ../../config/development.env ]; then
    load_env_file ../../config/development.env
fi

# 安装依赖
echo "检查依赖..."
pip install -q fastapi uvicorn[standard]

# 启动服务器
echo ""
echo "启动 API 服务器 (端口 8083)..."
echo "API 文档: http://localhost:8083/docs"
echo "健康检查: http://localhost:8083/health"
echo ""

python api_server.py
