#!/bin/bash

# 测试 R1 规则（金额一致性校验）

echo "========================================="
echo "测试 R1 规则：金额一致性校验"
echo "========================================="

BASE_URL="http://localhost:8082/api/rule-engine/api/rules"
RULE_ID="amount_consistency_check"

echo -e "\n1. 获取规则信息..."
curl -s "$BASE_URL/$RULE_ID" | python3 -m json.tool | head -20

echo -e "\n\n2. 测试场景1：金额一致（应该通过）"
echo "合同金额: 1000000, 系统金额: 1000000, 凭证金额: 1000000"
curl -s -X POST "$BASE_URL/$RULE_ID/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    },
    "test_mode": "real"
  }' | python3 -m json.tool

echo -e "\n\n3. 测试场景2：金额不一致（应该失败）"
echo "合同金额: 1000000, 系统金额: 1200000, 凭证金额: 1000000"
curl -s -X POST "$BASE_URL/$RULE_ID/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    },
    "external_data": {
      "system_amount": 1200000
    },
    "test_mode": "mock"
  }' | python3 -m json.tool

echo -e "\n\n4. 测试场景3：使用真实外部数据源"
echo "从 mock-data-sources 获取 BIZ2024001 的数据"
curl -s -X POST "$BASE_URL/$RULE_ID/test" \
  -H "Content-Type: application/json" \
  -d '{
    "business_id": "BIZ2024001",
    "extracted_fields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    },
    "test_mode": "real"
  }' | python3 -m json.tool

echo -e "\n========================================="
echo "测试完成"
echo "========================================="
