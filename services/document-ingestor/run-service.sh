#!/bin/bash

# 启动服务（后台运行）

set -e

cd "$(dirname "$0")"

echo "启动 Document Ingestor Service..."

# 激活虚拟环境
source venv/bin/activate

# 加载环境变量
export $(cat ../../config/development.env | grep -v '^#' | xargs)

# 启动服务（后台运行）
nohup python main.py > service.log 2>&1 &

# 保存 PID
echo $! > service.pid

echo "✅ 服务已启动"
echo "   PID: $(cat service.pid)"
echo "   日志: service.log"
echo "   URL: http://localhost:8001"
echo
echo "查看日志: tail -f service.log"
echo "停止服务: kill \$(cat service.pid)"
