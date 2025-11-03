#!/bin/bash

# 简单的规则验证脚本

BASE_URL="http://localhost:8082/api/rule-engine/api"

echo "========================================="
echo "规则引擎验证"
echo "========================================="
echo ""

# 1. 检查数据库中的规则
echo "1. 检查数据库中的规则..."
PGPASSWORD=postgres123 psql -h localhost -U postgres -d contract_db -c "
SELECT 
    rule_id, 
    rule_name, 
    enabled, 
    priority,
    severity
FROM rules 
ORDER BY priority;
"
echo ""

# 2. 检查规则数据源
echo "2. 检查规则数据源配置..."
PGPASSWORD=postgres123 psql -h localhost -U postgres -d contract_db -c "
SELECT 
    rule_id, 
    source_type, 
    field_name, 
    alias,
    sort_order
FROM rule_data_sources 
ORDER BY rule_id, sort_order;
"
echo ""

# 3. 通过 API 获取规则
echo "3. 通过 API 获取所有规则..."
echo "GET $BASE_URL/rules"
curl -s "$BASE_URL/rules" | python3 -m json.tool 2>/dev/null || curl -s "$BASE_URL/rules"
echo ""
echo ""

# 4. 获取单个规则详情
echo "4. 获取规则 R1 详情..."
echo "GET $BASE_URL/rules/R1"
curl -s "$BASE_URL/rules/R1" | python3 -m json.tool 2>/dev/null || curl -s "$BASE_URL/rules/R1"
echo ""
echo ""

echo "========================================="
echo "验证完成"
echo ""
echo "如果看到规则数据，说明规则引擎正常工作！"
echo ""
echo "下一步可以测试规则执行："
echo "  ./test-rules.sh"
echo "========================================="
