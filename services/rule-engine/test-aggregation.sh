#!/bin/bash

# 测试规则执行聚合功能

BASE_URL="http://localhost:8081"

echo "=========================================="
echo "测试规则执行聚合功能"
echo "=========================================="
echo ""

# 准备测试数据
CONTRACT_ID="TEST_CONTRACT_001"
BUSINESS_TYPE="purchase"

echo "1. 执行批量规则校验"
echo "----------------------------------------"
BATCH_RESPONSE=$(curl -s -X POST "${BASE_URL}/api/rule-execution/batch" \
  -H "Content-Type: application/json" \
  -d "{
    \"businessId\": \"${CONTRACT_ID}\",
    \"businessType\": \"${BUSINESS_TYPE}\",
    \"inputData\": {
      \"contractAmount\": 5000000,
      \"contractType\": \"purchase\",
      \"partyAName\": \"测试公司A\",
      \"partyBName\": \"测试公司B\",
      \"signDate\": \"2024-01-15\"
    },
    \"ruleIds\": [\"R1\", \"R2\", \"R3\"]
  }")

echo "$BATCH_RESPONSE" | jq '.'
BATCH_ID=$(echo "$BATCH_RESPONSE" | jq -r '.data.batchId')
echo ""
echo "批次ID: $BATCH_ID"
echo ""

# 等待执行完成
sleep 2

echo "2. 查询批次执行结果"
echo "----------------------------------------"
curl -s -X GET "${BASE_URL}/api/rule-execution/batch/${BATCH_ID}" | jq '.'
echo ""

echo "3. 查询业务对象的所有执行历史"
echo "----------------------------------------"
curl -s -X GET "${BASE_URL}/api/rule-execution/business/${CONTRACT_ID}" | jq '.'
echo ""

echo "4. 查询特定规则的执行历史"
echo "----------------------------------------"
curl -s -X GET "${BASE_URL}/api/rule-execution/rule/R1?limit=5" | jq '.'
echo ""

echo "5. 查询执行统计摘要"
echo "----------------------------------------"
curl -s -X GET "${BASE_URL}/api/rule-execution/summary?businessId=${CONTRACT_ID}" | jq '.'
echo ""

echo "=========================================="
echo "测试完成"
echo "=========================================="
