#!/usr/bin/env python
"""
测试模拟数据源服务
"""
import asyncio
import sys
import os
import logging

sys.path.insert(0, os.path.dirname(__file__))

from credit_system_mcp import get_mcp_tools as get_credit_tools
from mock_services_mcp import get_enterprise_mcp_tools, get_identity_mcp_tools

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)


async def test_credit_system():
    """测试信贷系统模拟服务"""
    print("=" * 60)
    print("测试 1: 信贷系统模拟服务")
    print("=" * 60)
    print()
    
    tools = get_credit_tools()
    
    # 测试工具列表
    tool_list = tools.list_tools()
    print(f"✓ 可用工具数量: {len(tool_list)}")
    for tool in tool_list:
        print(f"  - {tool['name']}: {tool['description']}")
    print()
    
    # 测试获取贷款额度
    print("测试获取贷款额度...")
    result = await tools.call_tool("get_loan_quota", {"business_id": "TEST_DOC_001"})
    if result.success:
        print(f"✓ 额度信息:")
        print(f"  客户名称: {result.data['customer_name']}")
        print(f"  授信额度: {result.data['quota_amount']}")
        print(f"  可用额度: {result.data['available_amount']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试获取还款计划
    print("测试获取还款计划...")
    result = await tools.call_tool("get_repayment_plans", {"business_id": "TEST_DOC_001"})
    if result.success:
        print(f"✓ 还款计划:")
        print(f"  总期数: {result.data['total_periods']}")
        print(f"  首期还款日: {result.data['repayment_plans'][0]['repayment_date']}")
        print(f"  首期金额: {result.data['repayment_plans'][0]['total_amount']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试获取合同登记
    print("测试获取合同登记...")
    result = await tools.call_tool("get_contract_registration", {"business_id": "TEST_DOC_001"})
    if result.success:
        print(f"✓ 合同登记:")
        print(f"  合同编号: {result.data['contract_number']}")
        print(f"  贷款金额: {result.data['loan_amount']}")
        print(f"  利率: {result.data['interest_rate']}")
        print(f"  借款人: {result.data['borrower']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试获取定价信息
    print("测试获取定价信息...")
    result = await tools.call_tool("get_pricing_info", {"business_id": "TEST_DOC_001"})
    if result.success:
        print(f"✓ 定价信息:")
        print(f"  基准利率: {result.data['base_rate']}")
        print(f"  利差: {result.data['spread']}")
        print(f"  最终利率: {result.data['final_rate']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()


async def test_enterprise_info():
    """测试企业信息模拟服务"""
    print("=" * 60)
    print("测试 2: 企业信息模拟服务")
    print("=" * 60)
    print()
    
    tools = get_enterprise_mcp_tools()
    
    # 测试工具列表
    tool_list = tools.list_tools()
    print(f"✓ 可用工具数量: {len(tool_list)}")
    for tool in tool_list:
        print(f"  - {tool['name']}: {tool['description']}")
    print()
    
    # 测试按名称查询
    print("测试按名称查询企业...")
    result = await tools.call_tool("get_enterprise_by_name", {"enterprise_name": "测试企业"})
    if result.success:
        print(f"✓ 企业信息:")
        print(f"  企业名称: {result.data['basic_info']['enterprise_name']}")
        print(f"  信用代码: {result.data['basic_info']['credit_code']}")
        print(f"  法定代表人: {result.data['basic_info']['legal_representative']}")
        print(f"  注册资本: {result.data['basic_info']['registered_capital']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试验证法定代表人
    print("测试验证法定代表人...")
    result = await tools.call_tool("verify_legal_representative", {
        "enterprise_name": "测试企业",
        "legal_representative": "测试法人"
    })
    if result.success:
        print(f"✓ 验证结果: {result.data['message']}")
        print(f"  是否有效: {result.data['is_valid']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试验证信用代码
    print("测试验证信用代码...")
    result = await tools.call_tool("verify_credit_code", {
        "enterprise_name": "测试企业",
        "credit_code": "91110000MA999999XX"
    })
    if result.success:
        print(f"✓ 验证结果: {result.data['message']}")
        print(f"  是否有效: {result.data['is_valid']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()


async def test_identity_check():
    """测试身份核查模拟服务"""
    print("=" * 60)
    print("测试 3: 身份核查模拟服务")
    print("=" * 60)
    print()
    
    tools = get_identity_mcp_tools()
    
    # 测试工具列表
    tool_list = tools.list_tools()
    print(f"✓ 可用工具数量: {len(tool_list)}")
    for tool in tool_list:
        print(f"  - {tool['name']}: {tool['description']}")
    print()
    
    # 测试验证身份（正常）
    print("测试验证身份（正常）...")
    result = await tools.call_tool("verify_identity", {
        "name": "张三",
        "id_number": "110101199001011234"
    })
    if result.success:
        print(f"✓ 验证结果:")
        print(f"  姓名: {result.data['name']}")
        print(f"  身份证号: {result.data['id_number']}")
        print(f"  是否有效: {result.data['is_valid']}")
        print(f"  是否匹配: {result.data['is_match']}")
        print(f"  是否过期: {result.data['is_expired']}")
        print(f"  是否黑名单: {result.data['is_blacklisted']}")
        print(f"  消息: {result.data['message']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试验证身份（黑名单）
    print("测试验证身份（黑名单）...")
    result = await tools.call_tool("verify_identity", {
        "name": "黑名单用户",
        "id_number": "110101198001011111"
    })
    if result.success:
        print(f"✓ 验证结果:")
        print(f"  是否有效: {result.data['is_valid']}")
        print(f"  是否黑名单: {result.data['is_blacklisted']}")
        print(f"  消息: {result.data['message']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()
    
    # 测试检查黑名单
    print("测试检查黑名单...")
    result = await tools.call_tool("check_blacklist", {
        "id_number": "110101198001011111"
    })
    if result.success:
        print(f"✓ 黑名单检查:")
        print(f"  是否在黑名单: {result.data['is_blacklisted']}")
        print(f"  消息: {result.data['message']}")
        if result.data['is_blacklisted'] and 'blacklist_record' in result.data:
            record = result.data['blacklist_record']
            print(f"  原因: {record['reason']}")
            print(f"  类型: {record['list_type']}")
            print(f"  严重程度: {record['severity']}")
    else:
        print(f"✗ 错误: {result.error_message}")
    print()


async def test_error_handling():
    """测试错误处理"""
    print("=" * 60)
    print("测试 4: 错误处理")
    print("=" * 60)
    print()
    
    tools = get_credit_tools()
    
    # 测试不存在的业务编号
    print("测试不存在的业务编号...")
    result = await tools.call_tool("get_loan_quota", {"business_id": "NONEXISTENT"})
    print(f"  成功: {result.success} (应该是 False)")
    print(f"  错误消息: {result.error_message}")
    print()
    
    # 测试无效的工具名
    print("测试无效的工具名...")
    result = await tools.call_tool("invalid_tool", {"business_id": "TEST_DOC_001"})
    print(f"  成功: {result.success} (应该是 False)")
    print(f"  错误消息: {result.error_message}")
    print()
    
    # 测试缺少必需参数
    print("测试缺少必需参数...")
    result = await tools.call_tool("get_loan_quota", {})
    print(f"  成功: {result.success} (应该是 False)")
    print(f"  错误消息: {result.error_message}")
    print()


async def main():
    """主测试函数"""
    print("\n")
    print("*" * 60)
    print("模拟数据源服务测试")
    print("*" * 60)
    print("\n")
    
    # 运行所有测试
    await test_credit_system()
    await test_enterprise_info()
    await test_identity_check()
    await test_error_handling()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()


if __name__ == "__main__":
    asyncio.run(main())
