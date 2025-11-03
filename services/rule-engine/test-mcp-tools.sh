#!/bin/bash

# 测试 rule_engine 的 MCP 工具接口
# 验证 run_rules 和 get_rule_results 工具

set -e

BASE_URL="http://localhost:8082"
MCP_URL="${BASE_URL}/mcp"

echo "========================================="
echo "测试 rule_engine MCP 工具接口"
echo "========================================="
echo

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试1: tools/list - 列出所有工具
echo "测试1: 调用 tools/list 列出所有工具"
echo "-------------------------------------------"
response=$(curl -s -X POST "${MCP_URL}" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/list",
    "id": 1
  }')

echo "响应:"
echo "$response" | jq .

# 验证工具列表
tool_count=$(echo "$response" | jq '.result.tools | length')
if [ "$tool_count" -ge 2 ]; then
    echo -e "${GREEN}✓ tools/list 成功${NC}"
    echo "  发现 $tool_count 个工具"
else
    echo -e "${RED}✗ tools/list 失败${NC}"
    exit 1
fi

# 提取工具名称
tools=$(echo "$response" | jq -r '.result.tools[].name')
echo "可用工具:"
echo "$tools"
echo

# 测试2: run_rules - 执行规则
echo "测试2: 调用 run_rules 执行规则比对"
echo "-------------------------------------------"
response=$(curl -s -X POST "${MCP_URL}" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "run_rules",
      "arguments": {
        "business_id": "MCP_TEST_001",
        "document_type": "loan_contract",
        "extracted_fields": {
          "loan_amount": 1000000,
          "voucher_amount": 1000000,
          "interest_rate": 0.045,
          "loan_term": 360
        },
        "external_data": {
          "credit_system": {
            "quota_usage_amount": 1000000,
            "pricing_rate": 0.045,
            "loan_term": 360
          }
        }
      }
    },
    "id": 2
  }')

echo "响应:"
echo "$response" | jq .

# 解析结果
if echo "$response" | jq -e '.result' > /dev/null 2>&1; then
    result_text=$(echo "$response" | jq -r '.result.content[0].text')
    batch_id=$(echo "$result_text" | jq -r '.batch_id')
    total_rules=$(echo "$result_text" | jq -r '.total_rules')
    passed_rules=$(echo "$result_text" | jq -r '.passed_rules')
    error_rules=$(echo "$result_text" | jq -r '.error_rules')
    
    echo -e "${GREEN}✓ run_rules 执行成功${NC}"
    echo "  批次ID: $batch_id"
    echo "  总规则数: $total_rules"
    echo "  通过: $passed_rules"
    echo "  错误: $error_rules"
else
    echo -e "${RED}✗ run_rules 执行失败${NC}"
    exit 1
fi
echo

# 测试3: get_rule_results - 查询结果（按批次ID）
echo "测试3: 调用 get_rule_results 查询规则结果（按批次ID）"
echo "-------------------------------------------"
response=$(curl -s -X POST "${MCP_URL}" \
  -H "Content-Type: application/json" \
  -d "{
    \"jsonrpc\": \"2.0\",
    \"method\": \"tools/call\",
    \"params\": {
      \"name\": \"get_rule_results\",
      \"arguments\": {
        \"batch_id\": \"$batch_id\"
      }
    },
    \"id\": 3
  }")

echo "响应:"
echo "$response" | jq .

if echo "$response" | jq -e '.result' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ get_rule_results (batch_id) 查询成功${NC}"
else
    echo -e "${RED}✗ get_rule_results (batch_id) 查询失败${NC}"
    exit 1
fi
echo

# 测试4: get_rule_results - 查询结果（按业务ID）
echo "测试4: 调用 get_rule_results 查询规则结果（按业务ID）"
echo "-------------------------------------------"
response=$(curl -s -X POST "${MCP_URL}" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "get_rule_results",
      "arguments": {
        "business_id": "MCP_TEST_001"
      }
    },
    "id": 4
  }')

echo "响应:"
echo "$response" | jq .

if echo "$response" | jq -e '.result' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ get_rule_results (business_id) 查询成功${NC}"
else
    echo -e "${RED}✗ get_rule_results (business_id) 查询失败${NC}"
    exit 1
fi
echo

# 测试5: 错误处理 - 缺少必需参数
echo "测试5: 错误处理 - 缺少必需参数"
echo "-------------------------------------------"
response=$(curl -s -X POST "${MCP_URL}" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "run_rules",
      "arguments": {
        "extracted_fields": {
          "loan_amount": 1000000
        }
      }
    },
    "id": 5
  }')

echo "响应:"
echo "$response" | jq .

if echo "$response" | jq -e '.error' > /dev/null 2>&1; then
    error_code=$(echo "$response" | jq -r '.error.code')
    error_message=$(echo "$response" | jq -r '.error.message')
    echo -e "${GREEN}✓ 错误处理正确${NC}"
    echo "  错误码: $error_code"
    echo "  错误消息: $error_message"
else
    echo -e "${RED}✗ 错误处理失败${NC}"
    exit 1
fi
echo

# 测试6: 错误处理 - 未知工具
echo "测试6: 错误处理 - 未知工具"
echo "-------------------------------------------"
response=$(curl -s -X POST "${MCP_URL}" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
      "name": "unknown_tool",
      "arguments": {}
    },
    "id": 6
  }')

echo "响应:"
echo "$response" | jq .

if echo "$response" | jq -e '.error' > /dev/null 2>&1; then
    echo -e "${GREEN}✓ 未知工具错误处理正确${NC}"
else
    echo -e "${RED}✗ 未知工具错误处理失败${NC}"
    exit 1
fi
echo

echo "========================================="
echo -e "${GREEN}所有 MCP 工具测试通过！${NC}"
echo "========================================="

