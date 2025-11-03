#!/bin/bash

# 测试 MCP initialize 方法

echo "========================================="
echo "测试 MCP initialize 方法"
echo "========================================="
echo ""

BASE_URL="https://rule-engine.ljy.life/api/rule-engine"

# 测试 initialize 请求（模拟 Dify 的连接请求）
echo "发送 initialize 请求..."
RESPONSE=$(curl -s -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2024-11-05",
      "capabilities": {},
      "clientInfo": {
        "name": "dify-client",
        "version": "1.0.0"
      }
    }
  }')

echo "响应："
echo "$RESPONSE" | jq .
echo ""

# 检查响应格式
if echo "$RESPONSE" | jq -e '.result.protocolVersion' > /dev/null 2>&1; then
    echo "✅ protocolVersion 存在"
else
    echo "❌ protocolVersion 缺失"
fi

if echo "$RESPONSE" | jq -e '.result.serverInfo' > /dev/null 2>&1; then
    echo "✅ serverInfo 存在"
else
    echo "❌ serverInfo 缺失"
fi

if echo "$RESPONSE" | jq -e '.result.capabilities' > /dev/null 2>&1; then
    echo "✅ capabilities 存在"
else
    echo "❌ capabilities 缺失"
fi

if echo "$RESPONSE" | jq -e '.result.capabilities.tools' > /dev/null 2>&1; then
    echo "✅ tools capability 存在"
else
    echo "❌ tools capability 缺失"
fi

echo ""
echo "========================================="
echo "测试完成"
echo "========================================="

