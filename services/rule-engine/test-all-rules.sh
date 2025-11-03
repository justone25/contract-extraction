#!/bin/bash

# 综合测试 R1-R5 规则

echo "========================================="
echo "综合测试 R1-R5 规则"
echo "========================================="

BASE_URL="http://localhost:8082/api/rule-engine/api/rules"

# 测试 R1: 金额一致性
echo -e "\n✓ R1: 金额一致性校验"
curl -s -X POST "$BASE_URL/amount_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{"business_id":"BIZ2024001","extracted_fields":{"loan_amount":1000000,"voucher_amount":1000000},"test_mode":"real"}' \
  | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"  结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'} - {data['message']}\")"

# 测试 R2: 利率一致性
echo -e "\n✓ R2: 利率一致性校验"
curl -s -X POST "$BASE_URL/interest_rate_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{"business_id":"BIZ2024001","extracted_fields":{"interest_rate":0.055},"test_mode":"real"}' \
  | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"  结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'} - {data['message']}\")"

# 测试 R3: 期限一致性
echo -e "\n✓ R3: 期限一致性校验"
curl -s -X POST "$BASE_URL/loan_term_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{"business_id":"BIZ2024001","extracted_fields":{"loan_term":365},"test_mode":"real"}' \
  | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"  结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'} - {data['message']}\")"

# 测试 R4: 还款方式一致性
echo -e "\n✓ R4: 还款方式一致性校验"
curl -s -X POST "$BASE_URL/repayment_method_consistency_check/test" \
  -H "Content-Type: application/json" \
  -d '{"business_id":"BIZ2024001","extracted_fields":{"repayment_method":"等额本息"},"test_mode":"real"}' \
  | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"  结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'} - {data['message']}\")"

# 测试 R5: 首期还款日期
echo -e "\n✓ R5: 首期还款日期校验"
curl -s -X POST "$BASE_URL/first_repayment_date_check/test" \
  -H "Content-Type: application/json" \
  -d '{"business_id":"BIZ2024001","extracted_fields":{"first_repayment_date":"2024-02-19T00:00:00"},"test_mode":"real"}' \
  | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"  结果: {'✅ PASSED' if data['passed'] else '❌ FAILED'} - {data['message']}\")"

echo -e "\n========================================="
echo "测试完成"
echo "========================================="
