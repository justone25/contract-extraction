#!/bin/bash

echo "========================================="
echo "完整 MCP 流程测试（模拟 Dify 连接）"
echo "========================================="
echo ""

BASE_URL="https://rule-engine.ljy.life/api/rule-engine"

# 步骤 1: initialize
echo "1. 发送 initialize 请求..."
INIT_RESPONSE=$(curl -s -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2024-11-05",
      "capabilities": {},
      "clientInfo": {
        "name": "dify",
        "version": "1.0.0"
      }
    }
  }')

echo "$INIT_RESPONSE" | jq .
echo ""

# 检查 initialize 是否成功
if echo "$INIT_RESPONSE" | jq -e '.result.protocolVersion' > /dev/null 2>&1; then
    echo "✅ initialize 成功"
else
    echo "❌ initialize 失败"
    exit 1
fi

echo ""
echo "2. 发送 tools/list 请求..."
TOOLS_RESPONSE=$(curl -s -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/list",
    "params": {}
  }')

echo "$TOOLS_RESPONSE" | jq '.result.tools[] | {name, description}'
echo ""

# 检查 tools/list 是否成功
if echo "$TOOLS_RESPONSE" | jq -e '.result.tools' > /dev/null 2>&1; then
    TOOL_COUNT=$(echo "$TOOLS_RESPONSE" | jq '.result.tools | length')
    echo "✅ tools/list 成功，找到 $TOOL_COUNT 个工具"
else
    echo "❌ tools/list 失败"
    exit 1
fi

echo ""
echo "========================================="
echo "✅ MCP 流程测试完成！"
echo "========================================="
