#!/bin/bash

# 设置 Python 虚拟环境脚本

set -e

echo "========================================="
echo "设置 Field Extractor 虚拟环境"
echo "========================================="

# 检查 Python 版本
PYTHON_CMD=""
if command -v python3.11 &> /dev/null; then
    PYTHON_CMD="python3.11"
elif command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo "错误: 未找到 Python 3.11+ 安装"
    exit 1
fi

echo "使用 Python: $PYTHON_CMD"
$PYTHON_CMD --version

# 创建虚拟环境
VENV_DIR="venv"

if [ -d "$VENV_DIR" ]; then
    echo "虚拟环境已存在: $VENV_DIR"
    read -p "是否删除并重新创建? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$VENV_DIR"
    else
        echo "使用现有虚拟环境"
    fi
fi

if [ ! -d "$VENV_DIR" ]; then
    echo "创建虚拟环境..."
    $PYTHON_CMD -m venv "$VENV_DIR"
    echo "✓ 虚拟环境创建成功"
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source "$VENV_DIR/bin/activate"

# 升级 pip
echo "升级 pip..."
pip install --upgrade pip setuptools wheel

# 安装依赖
echo "安装项目依赖..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    echo "创建 requirements.txt..."
    cat > requirements.txt << 'EOF'
# Field Extractor Service Dependencies
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.5.0
sqlalchemy==2.0.23
redis==5.0.1
pymilvus==2.3.3
httpx==0.25.2
python-multipart==0.0.6
EOF
    pip install -r requirements.txt
fi

echo ""
echo "========================================="
echo "✓ 设置完成！"
echo "========================================="
echo ""
echo "使用方法："
echo "  1. 激活虚拟环境:"
echo "     source venv/bin/activate"
echo ""
echo "  2. 运行测试:"
echo "     python test_semantic_retriever.py"
echo ""
echo "  3. 退出虚拟环境:"
echo "     deactivate"
echo ""
