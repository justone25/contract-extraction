#!/bin/bash

# 测试 R2 和 R3 规则

echo "========================================="
echo "测试 R2-R3 规则"
echo "========================================="

BASE_URL="http://localhost:8082/api/rule-engine/api/rules"

echo -e "\n========================================="
echo "R2: 利率一致性校验"
echo "========================================="

echo -e "\n1. 获取 R2 规则信息..."
curl -s "$BASE_URL/interest_rate_consistency_check" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"规则名称: {data['rule_name']}\"); print(f\"验证逻辑: {data['validation_logic']}\"); print(f\"数据源: {[ds['alias'] for ds in data['data_sources']]}\")"

echo -e "\n\n2. 测试场景1：利率一致（应该通过）"
echo "合同利率: 0.045, 系统利率: 0.045"
curl -s -X POST "$BASE_URL/interest_rate_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "interest_rate": 0.045
    },
    "test_mode": "real"
  }' | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'}\"); print(f\"消息: {data['message']}\")"

echo -e "\n\n3. 测试场景2：利率不一致（应该失败）"
echo "合同利率: 0.045, 系统利率: 0.05"
curl -s -X POST "$BASE_URL/interest_rate_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "interest_rate": 0.05
    },
    "external_data": {
      "system_rate": 0.045
    },
    "test_mode": "mock"
  }' | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'}\"); print(f\"消息: {data['message']}\")"

echo -e "\n\n========================================="
echo "R3: 期限一致性校验"
echo "========================================="

echo -e "\n1. 获取 R3 规则信息..."
curl -s "$BASE_URL/loan_term_consistency_check" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"规则名称: {data['rule_name']}\"); print(f\"验证逻辑: {data['validation_logic']}\"); print(f\"数据源: {[ds['alias'] for ds in data['data_sources']]}\")"

echo -e "\n\n2. 测试场景1：期限一致（应该通过）"
echo "合同期限: 360天, 系统期限: 360天"
curl -s -X POST "$BASE_URL/loan_term_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "loan_term": 360
    },
    "test_mode": "real"
  }' | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'}\"); print(f\"消息: {data['message']}\")"

echo -e "\n\n3. 测试场景2：期限不一致（应该失败）"
echo "合同期限: 360天, 系统期限: 180天"
curl -s -X POST "$BASE_URL/loan_term_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "loan_term": 180
    },
    "external_data": {
      "system_term": 360
    },
    "test_mode": "mock"
  }' | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'}\"); print(f\"消息: {data['message']}\")"

echo -e "\n\n========================================="
echo "测试完成"
echo "========================================="
