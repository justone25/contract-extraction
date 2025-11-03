#!/bin/bash

# 运行 MCP 工具测试脚本（使用虚拟环境）

set -e

echo "========================================="
echo "运行 Field Extractor MCP 工具测试"
echo "========================================="
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 检查虚拟环境
VENV_DIR="venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "❌ 错误: 虚拟环境不存在"
    echo "请先运行: ./setup-venv.sh"
    exit 1
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source "$VENV_DIR/bin/activate"

# 检查 Python
echo "Python 版本: $(python --version)"
echo ""

# 加载环境变量
if [ -f "../../config/development.env" ]; then
    echo "加载环境变量..."
    export $(cat ../../config/development.env | grep -v '^#' | xargs)
    echo "✓ 环境变量已加载"
    echo ""
fi

# 检查 API Key
if [ -z "$DEEPSEEK_OCR_API_KEY" ]; then
    echo "❌ 错误: 未找到 DEEPSEEK_OCR_API_KEY 环境变量"
    echo "请设置环境变量或在 config/development.env 中配置"
    exit 1
fi

echo "API Key: ${DEEPSEEK_OCR_API_KEY:0:20}..."
echo ""

# 运行测试
echo "========================================="
echo "开始测试..."
echo "========================================="
echo ""

if [ "$1" == "simple" ]; then
    echo "运行简化测试..."
    python test_mcp_simple.py
else
    echo "运行完整测试..."
    python test_mcp_tools.py
fi

echo ""
echo "========================================="
echo "✓ 测试完成"
echo "========================================="

# 退出虚拟环境
deactivate
