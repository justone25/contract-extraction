#!/bin/bash

# 测试 Dify MCP 集成

echo "========================================="
echo "测试 Rule Engine MCP 端点 for Dify"
echo "========================================="
echo ""

BASE_URL="https://rule-engine.ljy.life/api/rule-engine"

# 测试 1: 健康检查
echo "1. 测试健康检查..."
curl -s "${BASE_URL}/mcp/health" | jq .
echo ""

# 测试 2: MCP tools/list (Dify 授权时会调用这个)
echo "2. 测试 MCP tools/list (Dify 授权检查)..."
curl -s -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list",
    "params": {}
  }' | jq .
echo ""

# 测试 3: 测试 OPTIONS 请求 (CORS 预检)
echo "3. 测试 CORS 预检..."
curl -s -X OPTIONS "${BASE_URL}/mcp" \
  -H "Origin: https://cloud.dify.ai" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Content-Type" \
  -v 2>&1 | grep -i "access-control"
echo ""

# 测试 4: 测试带 Origin 的 POST 请求
echo "4. 测试带 Origin 的请求..."
curl -s -X POST "${BASE_URL}/mcp" \
  -H "Content-Type: application/json" \
  -H "Origin: https://cloud.dify.ai" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list",
    "params": {}
  }' \
  -v 2>&1 | grep -i "access-control"
echo ""

echo "========================================="
echo "测试完成"
echo "========================================="

