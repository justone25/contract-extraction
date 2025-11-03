#!/usr/bin/env python
"""
测试数值标准化模块
"""
import sys
import os
from decimal import Decimal

sys.path.insert(0, os.path.dirname(__file__))

from value_normalizer import ValueNormalizer, get_normalizer


def test_normalize_amount():
    """测试金额标准化"""
    print("=" * 60)
    print("测试金额标准化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        ("壹佰万元", Decimal('1000000')),
        ("一千万元", Decimal('10000000')),
        ("五十万元", Decimal('500000')),
        ("1,000,000.00", Decimal('1000000.00')),
        ("100万元", Decimal('1000000')),
        ("50万元", Decimal('500000')),
        ("1000000", Decimal('1000000')),
        ("10亿元", Decimal('1000000000')),
        ("5.5万元", Decimal('55000')),
    ]
    
    for raw_text, expected in test_cases:
        value, error = normalizer.normalize_amount(raw_text)
        status = "✓" if value == expected else "✗"
        print(f"{status} '{raw_text}' -> {value}")
        if error:
            print(f"    错误: {error}")
        if value != expected:
            print(f"    期望: {expected}")
        print()


def test_normalize_date():
    """测试日期标准化"""
    print("=" * 60)
    print("测试日期标准化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        ("2024年1月1日", "2024-01-01"),
        ("2024年12月31日", "2024-12-31"),
        ("2024-01-01", "2024-01-01"),
        ("2024/1/1", "2024-01-01"),
        ("2024.1.1", "2024-01-01"),
        ("2024年1月1日", "2024-01-01"),
    ]
    
    for raw_text, expected in test_cases:
        value, error = normalizer.normalize_date(raw_text)
        status = "✓" if value == expected else "✗"
        print(f"{status} '{raw_text}' -> {value}")
        if error:
            print(f"    错误: {error}")
        if value != expected:
            print(f"    期望: {expected}")
        print()


def test_normalize_rate():
    """测试利率标准化"""
    print("=" * 60)
    print("测试利率标准化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        ("5.5%", Decimal('0.055')),
        ("5.5", Decimal('5.5')),
        ("10%", Decimal('0.10')),
        ("0.055", Decimal('0.055')),
        ("12.5%", Decimal('0.125')),
    ]
    
    for raw_text, expected in test_cases:
        value, error = normalizer.normalize_rate(raw_text)
        status = "✓" if value == expected else "✗"
        print(f"{status} '{raw_text}' -> {value}")
        if error:
            print(f"    错误: {error}")
        if value != expected:
            print(f"    期望: {expected}, 实际: {value}")
        print()


def test_normalize_term():
    """测试期限标准化"""
    print("=" * 60)
    print("测试期限标准化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        ("12个月", 12),
        ("1年", 12),
        ("24个月", 24),
        ("2年", 24),
        ("360天", 12),
        ("12", 12),
    ]
    
    for raw_text, expected in test_cases:
        value, error = normalizer.normalize_term(raw_text)
        status = "✓" if value == expected else "✗"
        print(f"{status} '{raw_text}' -> {value} 个月")
        if error:
            print(f"    错误: {error}")
        if value != expected:
            print(f"    期望: {expected}")
        print()


def test_normalize_value():
    """测试通用标准化"""
    print("=" * 60)
    print("测试通用标准化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        ("壹佰万元", "amount", Decimal('1000000')),
        ("2024年1月1日", "date", "2024-01-01"),
        ("5.5%", "rate", Decimal('0.055')),
        ("12个月", "term", 12),
        ("1,000", "number", Decimal('1000')),
        ("张三", "string", "张三"),
    ]
    
    for raw_text, field_type, expected in test_cases:
        value, error = normalizer.normalize_value(raw_text, field_type)
        status = "✓" if value == expected else "✗"
        print(f"{status} {field_type}: '{raw_text}' -> {value}")
        if error:
            print(f"    错误: {error}")
        if value != expected:
            print(f"    期望: {expected}")
        print()


def test_format_amount():
    """测试金额格式化"""
    print("=" * 60)
    print("测试金额格式化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        (Decimal('1000000'), "1,000,000.00元"),
        (Decimal('500000'), "500,000.00元"),
        (Decimal('1234567.89'), "1,234,567.89元"),
    ]
    
    for amount, expected in test_cases:
        formatted = normalizer.format_amount(amount)
        status = "✓" if formatted == expected else "✗"
        print(f"{status} {amount} -> {formatted}")
        if formatted != expected:
            print(f"    期望: {expected}")
        print()


def test_format_rate():
    """测试利率格式化"""
    print("=" * 60)
    print("测试利率格式化")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        (Decimal('0.055'), "5.50%"),
        (Decimal('0.10'), "10.00%"),
        (Decimal('0.125'), "12.50%"),
    ]
    
    for rate, expected in test_cases:
        formatted = normalizer.format_rate(rate)
        status = "✓" if formatted == expected else "✗"
        print(f"{status} {rate} -> {formatted}")
        if formatted != expected:
            print(f"    期望: {expected}")
        print()


def test_chinese_amount_parsing():
    """测试中文金额解析"""
    print("=" * 60)
    print("测试中文金额解析")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    test_cases = [
        ("壹佰万", 1000000),
        ("一千万", 10000000),
        ("五十万", 500000),
        ("三千五百万", 35000000),
        ("一亿", 100000000),
        ("十万", 100000),
        ("一百万", 1000000),
    ]
    
    for raw_text, expected in test_cases:
        value = normalizer._parse_chinese_amount(raw_text)
        status = "✓" if value == expected else "✗"
        print(f"{status} '{raw_text}' -> {value}")
        if value != expected:
            print(f"    期望: {expected}")
        print()


def test_edge_cases():
    """测试边界情况"""
    print("=" * 60)
    print("测试边界情况")
    print("=" * 60)
    print()
    
    normalizer = ValueNormalizer()
    
    print("1. 空字符串")
    value, error = normalizer.normalize_amount("")
    print(f"   结果: {value}, 错误: {error}")
    print()
    
    print("2. 无效金额")
    value, error = normalizer.normalize_amount("abc")
    print(f"   结果: {value}, 错误: {error}")
    print()
    
    print("3. 无效日期")
    value, error = normalizer.normalize_date("2024年13月1日")
    print(f"   结果: {value}, 错误: {error}")
    print()
    
    print("4. 无效利率")
    value, error = normalizer.normalize_rate("abc%")
    print(f"   结果: {value}, 错误: {error}")
    print()


def test_global_normalizer():
    """测试全局标准化器"""
    print("=" * 60)
    print("测试全局标准化器")
    print("=" * 60)
    print()
    
    normalizer1 = get_normalizer()
    normalizer2 = get_normalizer()
    
    print(f"两次获取的是同一个实例: {normalizer1 is normalizer2}")
    print()
    
    # 测试使用
    value, error = normalizer1.normalize_amount("100万元")
    print(f"标准化 '100万元': {value}")
    print()


if __name__ == "__main__":
    print("\n")
    print("*" * 60)
    print("数值标准化模块测试")
    print("*" * 60)
    print("\n")
    
    # 运行所有测试
    test_normalize_amount()
    test_normalize_date()
    test_normalize_rate()
    test_normalize_term()
    test_normalize_value()
    test_format_amount()
    test_format_rate()
    test_chinese_amount_parsing()
    test_edge_cases()
    test_global_normalizer()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()
