#!/bin/bash

# 快速激活虚拟环境脚本
# 使用方法: source activate.sh

if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ 虚拟环境已激活"
    echo "Python: $(which python)"
    echo "版本: $(python --version)"
else
    echo "错误: 虚拟环境不存在"
    echo "请先运行: ./setup-venv.sh"
fi
