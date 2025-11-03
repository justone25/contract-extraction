#!/bin/bash

# 设置 Mock Data Sources 虚拟环境脚本

set -e

echo "========================================="
echo "设置 Mock Data Sources 虚拟环境"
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
else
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
    echo "警告: requirements.txt 不存在，跳过依赖安装"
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
echo "     python test_mock_services.py"
echo ""
echo "  3. 退出虚拟环境:"
echo "     deactivate"
echo ""
