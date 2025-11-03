#!/bin/bash
# 测试 R11-R16 规则（合同编号与文档关联规则）
set -e

echo "=========================================="
echo "测试 R11-R16 规则：合同编号与文档关联规则"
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
# R11: 主合同编号一致性校验
# ============================================================================
echo "=========================================="
echo "R11: 主合同编号一致性校验"
echo "=========================================="
echo ""

# 测试场景1: 编号一致
test_rule "main_contract_number_consistency_check" "R11-编号一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "main_contract_number": "HT2024001",
    "voucher_contract_number": "HT2024001",
    "withdrawal_contract_number": "HT2024001"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 编号不一致
test_rule "main_contract_number_consistency_check" "R11-编号不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "main_contract_number": "HT2024001",
    "voucher_contract_number": "HT2024002",
    "withdrawal_contract_number": "HT2024001"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R12: 系统记录编号一致性校验
# ============================================================================
echo "=========================================="
echo "R12: 系统记录编号一致性校验"
echo "=========================================="
echo ""

# 测试场景1: 编号一致
test_rule "system_contract_number_consistency_check" "R12-编号一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "contract_number": "HT2024001"
  },
  "external_data": {
    "credit_system": {
      "contract_number": "HT2024001"
    }
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 编号不一致
test_rule "system_contract_number_consistency_check" "R12-编号不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "contract_number": "HT2024001"
  },
  "external_data": {
    "credit_system": {
      "contract_number": "HT2024002"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R13: 担保合同编号命名规则校验
# ============================================================================
echo "=========================================="
echo "R13: 担保合同编号命名规则校验"
echo "=========================================="
echo ""

# 测试场景1: 格式正确（主合同号 + -DB-数字）
test_rule "guarantee_contract_number_format_check" "R13-格式正确" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantee_contract_number": "HT2024001-DB-1"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 格式错误（缺少 -DB- 后缀）
test_rule "guarantee_contract_number_format_check" "R13-格式错误" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantee_contract_number": "HT2024001"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R14: 最高额融资合同编号格式校验
# ============================================================================
echo "=========================================="
echo "R14: 最高额融资合同编号格式校验"
echo "=========================================="
echo ""

# 测试场景1: 格式正确（ZG + 7位数字）
test_rule "max_credit_contract_number_format_check" "R14-格式正确" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_contract_number": "ZG2024001"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 格式错误（长度不对）
test_rule "max_credit_contract_number_format_check" "R14-格式错误" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_contract_number": "ZG24001"
  },
  "test_mode": "mock"
}' "false"

# 测试场景3: 格式错误（前缀不对）
test_rule "max_credit_contract_number_format_check" "R14-前缀错误" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_contract_number": "HT2024001"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R15: 借款合同编号格式校验
# ============================================================================
echo "=========================================="
echo "R15: 借款合同编号格式校验"
echo "=========================================="
echo ""

# 测试场景1: 格式正确（HT + 7位数字）
test_rule "loan_contract_number_format_check" "R15-格式正确" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "loan_contract_number": "HT2024001"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 格式错误（长度不对）
test_rule "loan_contract_number_format_check" "R15-格式错误" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "loan_contract_number": "HT24001"
  },
  "test_mode": "mock"
}' "false"

# 测试场景3: 格式错误（前缀不对）
test_rule "loan_contract_number_format_check" "R15-前缀错误" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "loan_contract_number": "ZG2024001"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R16: 合同签署日期校验
# ============================================================================
echo "=========================================="
echo "R16: 合同签署日期校验"
echo "=========================================="
echo ""

# 测试场景1: 签署日期存在
test_rule "contract_signing_date_check" "R16-日期存在" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "signing_date": "2024-01-15"
  },
  "test_mode": "mock"
}' "true"

# 测试场景2: 签署日期为空
test_rule "contract_signing_date_check" "R16-日期为空" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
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
