#!/bin/bash

# 快速测试硅基流动 API

set -e

echo "========================================="
echo "快速测试硅基流动 DeepSeek OCR API"
echo "========================================="
echo

# 加载环境变量
if [ -f ../../config/development.env ]; then
    export $(cat ../../config/development.env | grep -v '^#' | xargs)
fi

# 检查环境变量
if [ -z "$DEEPSEEK_OCR_API_KEY" ]; then
    echo "⚠️  未找到 DEEPSEEK_OCR_API_KEY，使用默认值"
    export DEEPSEEK_OCR_API_KEY="sk-elvcyfvvvwobgkiusktyrgttojdeknqiawjolzuzuqfloypt"
fi

if [ -z "$DEEPSEEK_OCR_URL" ]; then
    export DEEPSEEK_OCR_URL="https://api.siliconflow.cn/v1"
fi

echo "✓ API Key: ${DEEPSEEK_OCR_API_KEY:0:20}..."
echo "✓ API URL: $DEEPSEEK_OCR_URL"

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ 虚拟环境已激活"
else
    echo "❌ 虚拟环境不存在，请先运行 ./setup-venv.sh"
    exit 1
fi

echo
echo "运行 API 测试..."
python test_api_simple.py

echo
echo "========================================="
echo "测试完成"
echo "========================================="
