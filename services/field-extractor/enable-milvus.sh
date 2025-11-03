#!/bin/bash

# 启用 Milvus 向量检索功能

set -e

echo "========================================="
echo "启用 Milvus 向量检索功能"
echo "========================================="
echo

# 1. 检查 Milvus 是否运行
echo "步骤 1/3: 检查 Milvus 服务..."
if docker ps | grep -q milvus-standalone; then
    echo "✓ Milvus 正在运行"
    docker ps | grep milvus | awk '{print "  -", $NF}'
else
    echo "✗ Milvus 未运行"
    echo
    echo "请先启动 Milvus:"
    echo "  cd ../.."
    echo "  docker-compose up -d milvus-standalone"
    exit 1
fi
echo

# 2. 检查虚拟环境
echo "步骤 2/3: 检查 Python 虚拟环境..."
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，正在创建..."
    ./setup-venv.sh
fi
echo

# 3. 安装 pymilvus
echo "步骤 3/3: 安装 pymilvus..."
source venv/bin/activate

# 检查是否已安装
if python -c "import pymilvus" 2>/dev/null; then
    echo "✓ pymilvus 已安装"
    python -c "import pymilvus; print(f'  版本: {pymilvus.__version__}')"
else
    echo "正在安装 pymilvus..."
    
    # 尝试安装
    if pip install pymilvus 2>&1 | grep -q "Successfully installed"; then
        echo "✓ pymilvus 安装成功"
    else
        echo "⚠️  标准安装失败，尝试预编译版本..."
        pip install pymilvus --no-build-isolation
    fi
fi
echo

# 4. 测试连接
echo "测试 Milvus 连接..."
python3 << 'EOF'
import sys
try:
    from pymilvus import connections, utility
    
    # 连接 Milvus
    connections.connect(
        alias="default",
        host="localhost",
        port="19530"
    )
    
    # 检查连接
    print("✓ 成功连接到 Milvus")
    print(f"  服务器版本: {utility.get_server_version()}")
    
    # 断开连接
    connections.disconnect("default")
    
except ImportError as e:
    print(f"✗ pymilvus 未安装: {e}")
    sys.exit(1)
except Exception as e:
    print(f"✗ 连接失败: {e}")
    print("\n请检查:")
    print("  1. Milvus 是否运行: docker ps | grep milvus")
    print("  2. 端口是否开放: nc -zv localhost 19530")
    sys.exit(1)
EOF

if [ $? -eq 0 ]; then
    echo
    echo "========================================="
    echo "✅ Milvus 向量检索已启用"
    echo "========================================="
    echo
    echo "现在可以运行完整测试:"
    echo "  source venv/bin/activate"
    echo "  export \$(cat ../../config/development.env | grep -v '^#' | xargs)"
    echo "  python test_semantic_retriever.py"
    echo
    echo "或运行字段提取测试（启用向量检索）:"
    echo "  python test_field_extraction_service.py"
    echo
else
    echo
    echo "========================================="
    echo "⚠️  Milvus 连接测试失败"
    echo "========================================="
    echo
    echo "但不用担心，代码已经做了优雅降级："
    echo "  - 模板匹配和 LLM 提取仍然可用"
    echo "  - 只是不能使用向量检索功能"
    echo
fi
