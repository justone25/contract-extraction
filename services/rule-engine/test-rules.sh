#!/bin/bash

# 规则引擎测试脚本
# 验证数据库驱动的规则引擎是否正常工作

BASE_URL="http://localhost:8082/api/rule-engine/api"

echo "========================================="
echo "规则引擎测试"
echo "========================================="
echo ""

# 1. 检查服务健康状态
echo "1. 检查服务健康状态..."
echo "尝试获取规则列表来验证服务状态..."
RULE_COUNT=$(curl -s "$BASE_URL/rules" | jq '. | length' 2>/dev/null)
if [ "$RULE_COUNT" != "" ]; then
  echo "✓ 服务正常运行，当前有 $RULE_COUNT 条规则"
else
  echo "✗ 服务未启动或无法访问"
fi
echo ""

# 2. 获取所有规则
echo "2. 获取所有规则..."
echo "GET $BASE_URL/rules"
curl -s "$BASE_URL/rules" | jq '.' || echo "获取规则失败"
echo ""

# 3. 获取特定规则
echo "3. 获取规则 R1..."
echo "GET $BASE_URL/rules/R1"
curl -s "$BASE_URL/rules/R1" | jq '.' || echo "规则 R1 不存在"
echo ""

# 4. 测试规则执行（金额一致性校验）
echo "4. 测试规则 R1 - 金额一致性校验（通过场景）..."
echo "POST $BASE_URL/rules/R1/test"
curl -s -X POST "$BASE_URL/rules/R1/test" \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST001",
    "extractedFields": {
      "loan_amount": 1000000,
      "voucher_amount": 1000000
    }
  }' | jq '.' || echo "测试失败"
echo ""

# 5. 测试规则执行（金额不一致场景）
echo "5. 测试规则 R1 - 金额一致性校验（失败场景）..."
curl -s -X POST "$BASE_URL/rules/R1/test" \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST002",
    "extractedFields": {
      "loan_amount": 1000000,
      "voucher_amount": 900000
    }
  }' | jq '.' || echo "测试失败"
echo ""

# 6. 测试规则 R2 - 利率校验
echo "6. 测试规则 R2 - 利率校验..."
echo "POST $BASE_URL/rules/R2/test"
curl -s -X POST "$BASE_URL/rules/R2/test" \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST003",
    "extractedFields": {
      "interest_rate": 0.045
    }
  }' | jq '.' || echo "测试失败"
echo ""

# 7. 测试规则 R3 - 期限校验
echo "7. 测试规则 R3 - 期限校验..."
echo "POST $BASE_URL/rules/R3/test"
curl -s -X POST "$BASE_URL/rules/R3/test" \
  -H "Content-Type: application/json" \
  -d '{
    "businessId": "TEST004",
    "extractedFields": {
      "loan_term": 360
    }
  }' | jq '.' || echo "测试失败"
echo ""

# 8. 查看数据库中的规则
echo "8. 查看数据库中的规则..."
echo "连接到 PostgreSQL 查询规则表..."
docker exec -i contract-postgres psql -U postgres -d contract_db -c "SELECT rule_id, rule_name, enabled, priority FROM rules ORDER BY priority;" 2>/dev/null || echo "数据库连接失败（请确保 Docker 容器 'contract-postgres' 正在运行）"
echo ""

# 9. 查看规则数据源配置
echo "9. 查看规则数据源配置..."
docker exec -i contract-postgres psql -U postgres -d contract_db -c "SELECT rule_id, source_type, field_name, alias, system_name FROM rule_data_sources ORDER BY rule_id, sort_order LIMIT 20;" 2>/dev/null || echo "数据库连接失败（请确保 Docker 容器 'contract-postgres' 正在运行）"
echo ""

echo "========================================="
echo "测试完成"
echo "========================================="
