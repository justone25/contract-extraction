#!/bin/bash

# Task 5.11 验证脚本

BASE_URL="http://localhost:8082"

echo "=========================================="
echo "Task 5.11 规则执行聚合功能验证"
echo "=========================================="
echo ""

# 测试数据
CONTRACT_ID="TEST_CONTRACT_$(date +%s)"
BUSINESS_TYPE="purchase"

echo "测试合同ID: $CONTRACT_ID"
echo ""

echo "1. 执行批量规则校验"
echo "----------------------------------------"
RESPONSE=$(curl -s -X POST "${BASE_URL}/api/rule-engine/api/execution/execute-all" \
  -H "Content-Type: application/json" \
  -d "{
    \"business_id\": \"${CONTRACT_ID}\",
    \"document_type\": \"loan_contract\",
    \"extracted_fields\": {
      \"loan_amount\": 5000000,
      \"interest_rate\": 0.045,
      \"loan_term\": 12,
      \"repayment_method\": \"等额本息\",
      \"first_repayment_date\": \"2024-02-15\",
      \"rate_type\": \"固定利率\",
      \"signing_date\": \"2024-01-15\",
      \"contract_number\": \"HT202401150001\"
    }
  }")

echo "$RESPONSE" | jq '.' 2>/dev/null || echo "$RESPONSE"
BATCH_ID=$(echo "$RESPONSE" | jq -r '.batchId // .data.batchId // empty' 2>/dev/null)
echo ""

if [ -z "$BATCH_ID" ]; then
    echo "⚠️  未能获取批次ID，尝试从响应中提取..."
    echo "响应内容: $RESPONSE"
    echo ""
fi

echo "2. 查询批次执行结果"
echo "----------------------------------------"
if [ ! -z "$BATCH_ID" ]; then
    curl -s -X GET "${BASE_URL}/api/rule-engine/api/execution/summary/${BATCH_ID}" | jq '.' 2>/dev/null
else
    echo "跳过（无批次ID）"
fi
echo ""

echo "3. 查询业务对象的执行历史"
echo "----------------------------------------"
curl -s -X GET "${BASE_URL}/api/rule-engine/api/execution/history/${CONTRACT_ID}" | jq '.' 2>/dev/null || echo "无数据或服务未响应"
echo ""

echo "=========================================="
echo "数据库验证"
echo "=========================================="
echo ""

echo "6. 查询规则执行批次表"
echo "----------------------------------------"
docker exec contract-postgres psql -U postgres -d contract_db -c "
SELECT 
    batch_id, 
    business_id, 
    total_rules, 
    passed_rules, 
    warning_rules, 
    error_rules,
    execution_status,
    duration_ms,
    created_at
FROM rule_execution_batch 
WHERE business_id = '${CONTRACT_ID}'
ORDER BY created_at DESC 
LIMIT 5;" 2>&1
echo ""

echo "7. 查询规则执行结果表"
echo "----------------------------------------"
docker exec contract-postgres psql -U postgres -d contract_db -c "
SELECT 
    rule_id,
    rule_name,
    business_id,
    passed,
    severity,
    error_message,
    execution_time
FROM rule_execution_result 
WHERE business_id = '${CONTRACT_ID}'
ORDER BY execution_time DESC 
LIMIT 10;" 2>&1
echo ""

echo "8. 查询审计日志表"
echo "----------------------------------------"
docker exec contract-postgres psql -U postgres -d contract_db -c "
SELECT 
    action,
    action_type,
    business_id,
    created_at
FROM rule_audit_log 
WHERE business_id = '${CONTRACT_ID}'
ORDER BY created_at DESC 
LIMIT 10;" 2>&1
echo ""

echo "9. 统计信息"
echo "----------------------------------------"
docker exec contract-postgres psql -U postgres -d contract_db -c "
SELECT 
    '批次总数' as metric,
    COUNT(*) as value
FROM rule_execution_batch
UNION ALL
SELECT 
    '结果总数' as metric,
    COUNT(*) as value
FROM rule_execution_result
UNION ALL
SELECT 
    '审计日志总数' as metric,
    COUNT(*) as value
FROM rule_audit_log;" 2>&1
echo ""

echo "=========================================="
echo "验证完成"
echo "=========================================="
