#!/bin/bash

# 规则管理 API 测试脚本

BASE_URL="http://localhost:8082/api/rules"
USER_ID="admin"

echo "========================================="
echo "规则管理 API 测试"
echo "========================================="

# 1. 获取所有规则
echo -e "\n1. 获取所有规则"
curl -s -X GET "$BASE_URL" | jq '.'

# 2. 获取启用的规则
echo -e "\n2. 获取启用的规则"
curl -s -X GET "$BASE_URL/enabled" | jq '.'

# 3. 获取特定规则
echo -e "\n3. 获取规则 R1"
curl -s -X GET "$BASE_URL/R1" | jq '.'

# 4. 获取规则统计
echo -e "\n4. 获取规则统计"
curl -s -X GET "$BASE_URL/statistics" | jq '.'

# 5. 搜索规则
echo -e "\n5. 搜索规则（关键词：金额）"
curl -s -X GET "$BASE_URL?keyword=金额" | jq '.'

# 6. 创建新规则
echo -e "\n6. 创建新规则 R30"
curl -s -X POST "$BASE_URL" \
  -H "Content-Type: application/json" \
  -H "X-User-Id: $USER_ID" \
  -d '{
    "rule_id": "R30",
    "rule_name": "测试规则",
    "description": "这是一个测试规则",
    "priority": 30,
    "severity": "warning",
    "enabled": true,
    "validation_logic": "#field1 > 0",
    "error_message": "字段校验失败",
    "remedy_suggestion": "请检查字段值",
    "data_sources": [
      {
        "source_type": "contract",
        "field_name": "test_field",
        "alias": "field1",
        "sort_order": 1
      }
    ]
  }' | jq '.'

# 7. 更新规则
echo -e "\n7. 更新规则 R30"
curl -s -X PUT "$BASE_URL/R30" \
  -H "Content-Type: application/json" \
  -H "X-User-Id: $USER_ID" \
  -d '{
    "rule_id": "R30",
    "rule_name": "更新后的测试规则",
    "description": "这是一个更新后的测试规则",
    "priority": 30,
    "severity": "info",
    "enabled": true,
    "validation_logic": "#field1 > 10",
    "error_message": "字段值必须大于10",
    "remedy_suggestion": "请增加字段值",
    "data_sources": [
      {
        "source_type": "contract",
        "field_name": "test_field",
        "alias": "field1",
        "sort_order": 1
      }
    ]
  }' | jq '.'

# 8. 禁用规则
echo -e "\n8. 禁用规则 R30"
curl -s -X POST "$BASE_URL/R30/disable" \
  -H "X-User-Id: $USER_ID" | jq '.'

# 9. 启用规则
echo -e "\n9. 启用规则 R30"
curl -s -X POST "$BASE_URL/R30/enable" \
  -H "X-User-Id: $USER_ID" | jq '.'

# 10. 获取规则变更历史
echo -e "\n10. 获取规则 R30 的变更历史"
curl -s -X GET "$BASE_URL/R30/history" | jq '.'

# 11. 重新加载规则
echo -e "\n11. 重新加载所有规则"
curl -s -X POST "$BASE_URL/reload" \
  -H "X-User-Id: $USER_ID" | jq '.'

# 12. 删除规则
echo -e "\n12. 删除规则 R30"
curl -s -X DELETE "$BASE_URL/R30" \
  -H "X-User-Id: $USER_ID"

echo -e "\n========================================="
echo "测试完成"
echo "========================================="
