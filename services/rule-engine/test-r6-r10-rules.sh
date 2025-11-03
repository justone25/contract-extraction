#!/bin/bash

# 测试 R6-R10 规则（利率与定价规则）

set -e

echo "=========================================="
echo "测试 R6-R10 规则：利率与定价规则"
echo "=========================================="
echo ""

BASE_URL="http://localhost:8082/api/rule-engine"

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试结果统计
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# 测试函数
test_rule() {
    local rule_id=$1
    local rule_name=$2
    local test_data=$3
    local expected_result=$4
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo "----------------------------------------"
    echo "测试规则: $rule_name ($rule_id)"
    echo "----------------------------------------"
    
    # 发送测试请求
    response=$(curl -s -X POST "$BASE_URL/api/rules/$rule_id/test" \
        -H "Content-Type: application/json" \
        -d "$test_data")
    
    # 提取结果
    passed=$(echo "$response" | jq -r '.passed')
    
    echo "测试数据: $test_data"
    echo "响应: $response"
    echo ""
    
    # 验证结果
    if [ "$passed" == "$expected_result" ]; then
        echo -e "${GREEN}✓ 测试通过${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        echo -e "${RED}✗ 测试失败${NC}"
        echo "期望结果: $expected_result, 实际结果: $passed"
        FAILED_TESTS=$((FAILED_TESTS + 1))
    fi
    echo ""
}

echo "等待服务启动..."
sleep 2

# ============================================================================
# R6: 利率类型一致性校验
# ============================================================================

echo "=========================================="
echo "R6: 利率类型一致性校验"
echo "=========================================="
echo ""

# 测试场景1: 利率类型一致（固定利率）
test_rule "rate_type_consistency_check" "R6-利率类型一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "rate_type": "fixed"
  },
  "test_mode": "real"
}' "true"

# 测试场景2: 利率类型不一致
test_rule "rate_type_consistency_check" "R6-利率类型不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "rate_type": "floating"
  },
  "test_mode": "real"
}' "false"

# ============================================================================
# R7: 借款凭证利率一致性校验
# ============================================================================

echo "=========================================="
echo "R7: 借款凭证利率一致性校验"
echo "=========================================="
echo ""

# 测试场景1: 凭证利率与系统一致
test_rule "voucher_rate_consistency_check" "R7-凭证利率一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "voucher_interest_rate": 0.055
  },
  "test_mode": "real"
}' "true"

# 测试场景2: 凭证利率与系统不一致
test_rule "voucher_rate_consistency_check" "R7-凭证利率不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "voucher_interest_rate": 0.06
  },
  "test_mode": "real"
}' "false"

# ============================================================================
# R8: 提款申请书利率一致性校验
# ============================================================================

echo "=========================================="
echo "R8: 提款申请书利率一致性校验"
echo "=========================================="
echo ""

# 测试场景1: 提款申请书利率与主合同一致
test_rule "withdrawal_rate_consistency_check" "R8-提款利率一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_rate": 0.055,
    "interest_rate": 0.055
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 提款申请书利率与主合同不一致
test_rule "withdrawal_rate_consistency_check" "R8-提款利率不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_rate": 0.06,
    "interest_rate": 0.055
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R9: 提款申请书金额和用途校验
# ============================================================================

echo "=========================================="
echo "R9: 提款申请书金额和用途校验"
echo "=========================================="
echo ""

# 测试场景1: 提款金额合理且用途已填写
test_rule "withdrawal_amount_purpose_check" "R9-金额用途正常" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_amount": 800000,
    "loan_amount": 1000000,
    "withdrawal_application_purpose": "流动资金周转"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 提款金额超过主合同金额
test_rule "withdrawal_amount_purpose_check" "R9-金额超限" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_amount": 1200000,
    "loan_amount": 1000000,
    "withdrawal_application_purpose": "流动资金周转"
  },
  "test_mode": "mock"
}' "false"

# 测试场景3: 用途未填写
test_rule "withdrawal_amount_purpose_check" "R9-用途未填写" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_amount": 800000,
    "loan_amount": 1000000,
    "withdrawal_application_purpose": null
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R10: 提款申请书日期校验
# ============================================================================

echo "=========================================="
echo "R10: 提款申请书日期校验"
echo "=========================================="
echo ""

# 测试场景1: 日期已填写
test_rule "withdrawal_date_check" "R10-日期已填写" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_date": "2024-06-15",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 日期未填写
test_rule "withdrawal_date_check" "R10-日期未填写" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "withdrawal_application_date": null,
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# 测试总结
# ============================================================================

echo "=========================================="
echo "测试总结"
echo "=========================================="
echo "总测试数: $TOTAL_TESTS"
echo -e "通过: ${GREEN}$PASSED_TESTS${NC}"
echo -e "失败: ${RED}$FAILED_TESTS${NC}"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    echo -e "${GREEN}✓ 所有测试通过！${NC}"
    exit 0
else
    echo -e "${RED}✗ 有测试失败${NC}"
    exit 1
fi
