#!/bin/bash
# 测试 R17-R27 规则（担保人与批复一致性规则）
set -e

echo "=========================================="
echo "测试 R17-R27 规则：担保人与批复一致性规则"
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
# R17: 担保人名称与批复一致性校验
# ============================================================================
echo "=========================================="
echo "R17: 担保人名称与批复一致性校验"
echo "=========================================="
echo ""

test_rule "guarantor_name_consistency_check" "R17-名称一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantor_name": "张三"
  },
  "external_data": {
    "credit_system": {
      "guarantor_name": "张三"
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantor_name_consistency_check" "R17-名称不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantor_name": "张三"
  },
  "external_data": {
    "credit_system": {
      "guarantor_name": "李四"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R18: 营业执照与工商信息一致性校验
# ============================================================================
echo "=========================================="
echo "R18: 营业执照与工商信息一致性校验"
echo "=========================================="
echo ""

test_rule "business_license_consistency_check" "R18-信息一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "license_approval_date": "2020-01-15",
    "license_status": "正常"
  },
  "external_data": {
    "enterprise_info": {
      "approval_date": "2020-01-15",
      "status": "正常"
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "business_license_consistency_check" "R18-日期不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "license_approval_date": "2020-01-15",
    "license_status": "正常"
  },
  "external_data": {
    "enterprise_info": {
      "approval_date": "2020-02-15",
      "status": "正常"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R19: 担保人身份证与身份核查系统校验
# ============================================================================
echo "=========================================="
echo "R19: 担保人身份证与身份核查系统校验"
echo "=========================================="
echo ""

test_rule "guarantor_identity_verification_check" "R19-身份有效" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantor_id_number": "110101199001011234"
  },
  "external_data": {
    "identity_check": {
      "is_valid": true
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantor_identity_verification_check" "R19-身份无效" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantor_id_number": "110101199001011234"
  },
  "external_data": {
    "identity_check": {
      "is_valid": false
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R20: 担保合同公章与工商登记信息一致性校验
# ============================================================================
echo "=========================================="
echo "R20: 担保合同公章与工商登记信息一致性校验"
echo "=========================================="
echo ""

test_rule "guarantee_seal_consistency_check" "R20-公章一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "seal_name": "北京测试公司",
    "seal_status": "正常"
  },
  "external_data": {
    "enterprise_info": {
      "seal_name": "北京测试公司"
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantee_seal_consistency_check" "R20-公章不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "seal_name": "北京测试公司",
    "seal_status": "正常"
  },
  "external_data": {
    "enterprise_info": {
      "seal_name": "上海测试公司"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R21: 担保范围一致性校验
# ============================================================================
echo "=========================================="
echo "R21: 担保范围一致性校验"
echo "=========================================="
echo ""

test_rule "guarantee_scope_consistency_check" "R21-范围一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_guarantee_scope": "本金、利息、违约金",
    "specific_guarantee_scope": "本金、利息、违约金"
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantee_scope_consistency_check" "R21-范围不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_guarantee_scope": "本金、利息、违约金",
    "specific_guarantee_scope": "本金、利息"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R22: 抵押物信息校验
# ============================================================================
echo "=========================================="
echo "R22: 抵押物信息校验"
echo "=========================================="
echo ""

test_rule "mortgage_property_info_check" "R22-信息一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "property_certificate_number": "京房权证2024001",
    "property_registration_date": "2024-01-15"
  },
  "external_data": {
    "credit_system": {
      "certificate_number": "京房权证2024001",
      "registration_date": "2024-01-15"
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "mortgage_property_info_check" "R22-权证号不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "property_certificate_number": "京房权证2024001",
    "property_registration_date": "2024-01-15"
  },
  "external_data": {
    "credit_system": {
      "certificate_number": "京房权证2024002",
      "registration_date": "2024-01-15"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R23: 质押物信息校验
# ============================================================================
echo "=========================================="
echo "R23: 质押物信息校验"
echo "=========================================="
echo ""

test_rule "pledge_property_info_check" "R23-信息一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "pledge_certificate_number": "存单2024001"
  },
  "external_data": {
    "credit_system": {
      "certificate_number": "存单2024001"
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "pledge_property_info_check" "R23-信息不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "pledge_certificate_number": "存单2024001"
  },
  "external_data": {
    "credit_system": {
      "certificate_number": "存单2024002"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R24: 担保金额一致性校验
# ============================================================================
echo "=========================================="
echo "R24: 担保金额一致性校验"
echo "=========================================="
echo ""

test_rule "guarantee_amount_consistency_check" "R24-金额一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantee_amount": 1000000,
    "main_contract_amount": 1000000
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantee_amount_consistency_check" "R24-金额不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantee_amount": 1000000,
    "main_contract_amount": 1500000
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R25: 担保期限覆盖校验
# ============================================================================
echo "=========================================="
echo "R25: 担保期限覆盖校验"
echo "=========================================="
echo ""

test_rule "guarantee_term_coverage_check" "R25-期限覆盖" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantee_start_date": "2024-01-01",
    "guarantee_end_date": "2025-12-31",
    "main_contract_start_date": "2024-01-15",
    "main_contract_end_date": "2025-01-15"
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantee_term_coverage_check" "R25-期限未覆盖" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "guarantee_start_date": "2024-02-01",
    "guarantee_end_date": "2025-12-31",
    "main_contract_start_date": "2024-01-15",
    "main_contract_end_date": "2025-01-15"
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R26: 批复担保合同存在性校验
# ============================================================================
echo "=========================================="
echo "R26: 批复担保合同存在性校验"
echo "=========================================="
echo ""

test_rule "approval_guarantee_existence_check" "R26-担保人齐全" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "actual_guarantors": "张三,李四,王五"
  },
  "external_data": {
    "credit_system": {
      "required_guarantors": "张三,李四"
    }
  },
  "test_mode": "mock"
}' "true"

test_rule "approval_guarantee_existence_check" "R26-担保人缺失" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "actual_guarantors": "张三"
  },
  "external_data": {
    "credit_system": {
      "required_guarantors": "张三,李四"
    }
  },
  "test_mode": "mock"
}' "false"

# ============================================================================
# R27: 担保期间一致性校验
# ============================================================================
echo "=========================================="
echo "R27: 担保期间一致性校验"
echo "=========================================="
echo ""

test_rule "guarantee_period_consistency_check" "R27-期间一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_guarantee_start": "2024-01-01",
    "max_credit_guarantee_end": "2025-12-31",
    "guarantee_start": "2024-01-01",
    "guarantee_end": "2025-12-31"
  },
  "test_mode": "mock"
}' "true"

test_rule "guarantee_period_consistency_check" "R27-期间不一致" \
'{
  "business_id": "TEST_DOC_001",
  "extracted_fields": {
    "max_credit_guarantee_start": "2024-01-01",
    "max_credit_guarantee_end": "2025-12-31",
    "guarantee_start": "2024-02-01",
    "guarantee_end": "2025-12-31"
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
