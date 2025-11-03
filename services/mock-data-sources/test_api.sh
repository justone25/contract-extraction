#!/bin/bash

# Mock Data Sources API 测试脚本

BASE_URL="http://localhost:8083"

echo "========================================="
echo "Mock Data Sources API 测试"
echo "========================================="
echo ""

# 1. 健康检查
echo "1. 健康检查..."
curl -s "$BASE_URL/health" | python3 -m json.tool
echo ""

# 2. 测试信贷系统 API
echo "2. 测试信贷系统 - 获取额度信息..."
curl -s "$BASE_URL/api/credit-system/get_quota_info?business_id=BIZ2024001" | python3 -m json.tool
echo ""

echo "3. 测试信贷系统 - 获取定价信息..."
curl -s "$BASE_URL/api/credit-system/get_pricing_info?business_id=BIZ2024001" | python3 -m json.tool
echo ""

# 3. 测试企业信息 API
echo "4. 测试企业信息 - 查询企业..."
curl -s "$BASE_URL/api/enterprise-info?identifier=%E6%9F%90%E6%9F%90%E7%A7%91%E6%8A%80%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8" | python3 -m json.tool
echo ""

# 4. 测试身份核查 API
echo "5. 测试身份核查..."
curl -s "$BASE_URL/api/identity-check?id_number=110101199001011234&name=%E5%BC%A0%E4%B8%89" | python3 -m json.tool
echo ""

echo "========================================="
echo "测试完成"
echo "========================================="
