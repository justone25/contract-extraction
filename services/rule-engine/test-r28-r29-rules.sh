#!/bin/bash
# 测试 R28-R29 规则（批复与决议关联、其他约定事项）
set -e

echo "=========================================="
echo "测试 R28-R29 规则：批复与决议关联、其他约定事项"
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
# R28: 决议与批复日期关联校验
# ============================================================================
echo "=========================================="
echo "R28: 决议与批复日期关联校验"
echo "=========================================="
echo ""

# 测试场景1: 日期顺序正确（决议 < 批复终审，担保合同 < 决议）
test_rule "resolution_approval_date_check" "R28-日期顺序正确" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "resolution_date": "2024-01-10",
    "guarantee_contract_date": "2024-01-05"
  },
  "external_data": {
    "credit_system": {
      "final_approval_date": "2024-01-15"
    }
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 决议日期晚于批复终审日期（错误）
test_rule "resolution_approval_date_check" "R28-决议日期晚于批复" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "resolution_date": "2024-01-20",
    "guarantee_contract_date": "2024-01-05"
  },
  "external_data": {
    "credit_system": {
      "final_approval_date": "2024-01-15"
    }
  },
  "test_mode": "mock"
}' "false"

# 测试场景3: 担保合同日期晚于决议日期（错误）
test_rule "resolution_approval_date_check" "R28-担保合同日期晚于决议" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "resolution_date": "2024-01-10",
    "guarantee_contract_date": "2024-01-15"
  },
  "external_data": {
    "credit_system": {
      "final_approval_date": "2024-01-20"
    }
  },
  "test_mode": "mock"
}' "false"

# 测试场景4: 边界情况 - 日期相等（应该失败，因为要求严格小于）
test_rule "resolution_approval_date_check" "R28-日期相等" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "resolution_date": "2024-01-10",
    "guarantee_contract_date": "2024-01-10"
  },
  "external_data": {
    "credit_system": {
      "final_approval_date": "2024-01-10"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R29: 其他约定事项与批复用途一致性校验
# ============================================================================
echo "=========================================="
echo "R29: 其他约定事项与批复用途一致性校验"
echo "=========================================="
echo ""

# 测试场景1: 其他约定事项包含贷款用途
test_rule "other_terms_loan_purpose_check" "R29-包含贷款用途" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "other_terms": "本次贷款用于借新还旧，偿还原合同HT2023001的借款本息"
  },
  "external_data": {
    "credit_system": {
      "loan_purpose": "借新还旧"
    }
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 其他约定事项不包含贷款用途
test_rule "other_terms_loan_purpose_check" "R29-不包含贷款用途" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "other_terms": "本次贷款用于流动资金周转"
  },
  "external_data": {
    "credit_system": {
      "loan_purpose": "借新还旧"
    }
  },
  "test_mode": "mock"
}' "false"

# 测试场景3: 批复无特殊用途（应该通过）
test_rule "other_terms_loan_purpose_check" "R29-批复无特殊用途" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "other_terms": "本次贷款用于流动资金周转"
  },
  "external_data": {
    "credit_system": {
      "loan_purpose": null
    }
  },
  "test_mode": "mock"
}' "true"

# 测试场景4: 完整的借新还旧描述
test_rule "other_terms_loan_purpose_check" "R29-完整描述" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "other_terms": "本次贷款用于借新还旧，用于偿还2023年1月15日签订的借款合同（合同编号：HT2023001）项下的借款本金1000万元及相应利息"
  },
  "external_data": {
    "credit_system": {
      "loan_purpose": "借新还旧"
    }
  },
  "test_mode": "mock"
}' "true"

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
