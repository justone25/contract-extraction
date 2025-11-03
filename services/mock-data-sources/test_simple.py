#!/usr/bin/env python
"""
简单测试模拟数据源服务（不通过 MCP）
"""
import sys
import os
import logging

sys.path.insert(0, os.path.dirname(__file__))

from credit_system_mock import get_credit_system_service
from enterprise_info_mock import get_enterprise_info_service
from identity_check_mock import get_identity_check_service

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)


def test_credit_system():
    """测试信贷系统模拟服务"""
    print("=" * 60)
    print("测试 1: 信贷系统模拟服务")
    print("=" * 60)
    print()
    
    service = get_credit_system_service()
    
    # 测试获取贷款额度
    print("测试获取贷款额度...")
    quota = service.get_quota("TEST_DOC_001")
    if quota:
        print(f"✓ 额度信息:")
        print(f"  客户名称: {quota.customer_name}")
        print(f"  授信额度: {quota.quota_amount}")
        print(f"  可用额度: {quota.available_amount}")
    else:
        print(f"✗ 未找到额度信息")
    print()
    
    # 测试获取还款计划
    print("测试获取还款计划...")
    plans = service.get_repayment_plans("TEST_DOC_001")
    if plans:
        print(f"✓ 还款计划:")
        print(f"  总期数: {len(plans)}")
        print(f"  首期还款日: {plans[0].repayment_date}")
        print(f"  首期金额: {plans[0].total_amount}")
    else:
        print(f"✗ 未找到还款计划")
    print()
    
    # 测试获取合同登记
    print("测试获取合同登记...")
    registration = service.get_contract_registration("TEST_DOC_001")
    if registration:
        print(f"✓ 合同登记:")
        print(f"  合同编号: {registration.contract_number}")
        print(f"  贷款金额: {registration.loan_amount}")
        print(f"  利率: {registration.interest_rate}")
        print(f"  借款人: {registration.borrower}")
    else:
        print(f"✗ 未找到合同登记")
    print()
    
    # 测试获取定价信息
    print("测试获取定价信息...")
    pricing = service.get_pricing("TEST_DOC_001")
    if pricing:
        print(f"✓ 定价信息:")
        print(f"  基准利率: {pricing.base_rate}")
        print(f"  利差: {pricing.spread}")
        print(f"  最终利率: {pricing.final_rate}")
    else:
        print(f"✗ 未找到定价信息")
    print()


def test_enterprise_info():
    """测试企业信息模拟服务"""
    print("=" * 60)
    print("测试 2: 企业信息模拟服务")
    print("=" * 60)
    print()
    
    service = get_enterprise_info_service()
    
    # 测试按名称查询
    print("测试按名称查询企业...")
    info = service.get_by_name("测试企业")
    if info:
        print(f"✓ 企业信息:")
        print(f"  企业名称: {info.basic_info.enterprise_name}")
        print(f"  信用代码: {info.basic_info.credit_code}")
        print(f"  法定代表人: {info.basic_info.legal_representative}")
        print(f"  注册资本: {info.basic_info.registered_capital}")
        print(f"  股东数量: {len(info.shareholders)}")
    else:
        print(f"✗ 未找到企业信息")
    print()
    
    # 测试验证法定代表人
    print("测试验证法定代表人...")
    is_valid = service.verify_legal_representative("测试企业", "测试法人")
    print(f"✓ 验证结果: {'通过' if is_valid else '不通过'}")
    print()
    
    # 测试验证信用代码
    print("测试验证信用代码...")
    is_valid = service.verify_credit_code("测试企业", "91110000MA999999XX")
    print(f"✓ 验证结果: {'通过' if is_valid else '不通过'}")
    print()
    
    # 测试验证公章
    print("测试验证公章...")
    is_valid = service.verify_official_seal("测试企业", "测试企业")
    print(f"✓ 验证结果: {'通过' if is_valid else '不通过'}")
    print()


def test_identity_check():
    """测试身份核查模拟服务"""
    print("=" * 60)
    print("测试 3: 身份核查模拟服务")
    print("=" * 60)
    print()
    
    service = get_identity_check_service()
    
    # 测试验证身份（正常）
    print("测试验证身份（正常）...")
    result = service.verify_identity("张三", "110101199001011234")
    print(f"✓ 验证结果:")
    print(f"  姓名: {result.name}")
    print(f"  身份证号: {result.id_number}")
    print(f"  是否有效: {result.is_valid}")
    print(f"  是否匹配: {result.is_match}")
    print(f"  是否过期: {result.is_expired}")
    print(f"  是否黑名单: {result.is_blacklisted}")
    print(f"  消息: {result.message}")
    print()
    
    # 测试验证身份（黑名单）
    print("测试验证身份（黑名单）...")
    result = service.verify_identity("黑名单用户", "110101198001011111")
    print(f"✓ 验证结果:")
    print(f"  是否有效: {result.is_valid}")
    print(f"  是否黑名单: {result.is_blacklisted}")
    print(f"  消息: {result.message}")
    print()
    
    # 测试检查黑名单
    print("测试检查黑名单...")
    is_blacklisted = service.check_blacklist("110101198001011111")
    print(f"✓ 黑名单检查: {'在黑名单中' if is_blacklisted else '不在黑名单中'}")
    if is_blacklisted:
        record = service.get_blacklist_record("110101198001011111")
        if record:
            print(f"  原因: {record.reason}")
            print(f"  类型: {record.list_type}")
            print(f"  严重程度: {record.severity}")
    print()
    
    # 测试获取身份信息
    print("测试获取身份信息...")
    identity = service.get_identity_info("110101199001011234")
    if identity:
        print(f"✓ 身份信息:")
        print(f"  姓名: {identity.name}")
        print(f"  性别: {identity.gender}")
        print(f"  出生日期: {identity.birth_date}")
        print(f"  地址: {identity.address}")
        print(f"  签发机关: {identity.issuing_authority}")
    else:
        print(f"✗ 未找到身份信息")
    print()


def test_data_consistency():
    """测试数据一致性"""
    print("=" * 60)
    print("测试 4: 数据一致性")
    print("=" * 60)
    print()
    
    credit_service = get_credit_system_service()
    identity_service = get_identity_check_service()
    
    # 获取合同登记中的借款人
    registration = credit_service.get_contract_registration("TEST_DOC_001")
    if registration:
        borrower_name = registration.borrower
        print(f"合同登记中的借款人: {borrower_name}")
        
        # 验证借款人身份
        result = identity_service.verify_identity(borrower_name, "110101199001011234")
        print(f"身份验证结果: {result.message}")
        print(f"✓ 数据一致性检查完成")
    print()


def main():
    """主测试函数"""
    print("\n")
    print("*" * 60)
    print("模拟数据源服务测试（简化版）")
    print("*" * 60)
    print("\n")
    
    # 运行所有测试
    test_credit_system()
    test_enterprise_info()
    test_identity_check()
    test_data_consistency()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()


if __name__ == "__main__":
    main()
