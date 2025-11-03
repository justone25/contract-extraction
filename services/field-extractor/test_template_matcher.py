#!/usr/bin/env python
"""
测试模板匹配引擎
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from template_matcher import TemplateMatcher, FieldSchema, ExtractionMethod

# 测试合同文本
TEST_CONTRACT_TEXT = """
流动资金借款合同

合同编号: HT2024001

第一条 贷款金额
贷款金额为人民币壹佰万元整（¥1,000,000.00）

第二条 贷款期限
贷款期限为12个月，自2024年1月1日起至2024年12月31日止。

第三条 贷款利率
贷款年利率为5.5%

第四条 还款方式
还款方式为按月等额本息还款

第五条 担保方式
（一）保证担保
保证人：某某公司

第六条 借款人和贷款人
借款人：张三
身份证号：110101199001011234

贷款人：某某银行
统一社会信用代码：91110000MA001234XX

签署日期：2024年1月1日
"""

# 测试章节数据
TEST_SECTIONS = [
    {
        'number': '第一条',
        'title': '贷款金额',
        'content': '贷款金额为人民币壹佰万元整（¥1,000,000.00）'
    },
    {
        'number': '第二条',
        'title': '贷款期限',
        'content': '贷款期限为12个月，自2024年1月1日起至2024年12月31日止。'
    },
    {
        'number': '第三条',
        'title': '贷款利率',
        'content': '贷款年利率为5.5%'
    },
    {
        'number': '第四条',
        'title': '还款方式',
        'content': '还款方式为按月等额本息还款'
    },
    {
        'number': '第六条',
        'title': '借款人和贷款人',
        'content': '借款人：张三\n身份证号：110101199001011234\n\n贷款人：某某银行\n统一社会信用代码：91110000MA001234XX'
    },
]


def test_load_schemas():
    """测试加载 Schema"""
    print("=" * 60)
    print("测试加载字段 Schema")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    schemas = matcher.get_schemas_for_contract_type("loan_contract")
    print(f"加载了 {len(schemas)} 个字段 Schema:")
    print()
    
    for schema in schemas:
        print(f"字段: {schema.name}")
        print(f"  描述: {schema.description}")
        print(f"  类型: {schema.field_type}")
        print(f"  提取方法: {schema.extraction_method.value}")
        print(f"  模式数量: {len(schema.patterns)}")
        print()


def test_extract_single_field():
    """测试提取单个字段"""
    print("=" * 60)
    print("测试提取单个字段")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    # 测试提取贷款金额
    schema = matcher.field_schemas.get("loan_amount")
    if schema:
        print(f"提取字段: {schema.name}")
        result = matcher.extract_field(schema, TEST_CONTRACT_TEXT, TEST_SECTIONS)
        
        print(f"  成功: {result.success}")
        print(f"  原始文本: {result.raw_text}")
        print(f"  提取值: {result.value}")
        print(f"  置信度: {result.confidence:.2f}")
        print(f"  方法: {result.method.value}")
        if result.error_message:
            print(f"  错误: {result.error_message}")
        print()


def test_extract_all_fields():
    """测试提取所有字段"""
    print("=" * 60)
    print("测试提取所有字段")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    results = matcher.extract_all_fields(
        "loan_contract",
        TEST_CONTRACT_TEXT,
        TEST_SECTIONS
    )
    
    print(f"提取了 {len(results)} 个字段:")
    print()
    
    for field_name, result in results.items():
        status = "✓" if result.success else "✗"
        print(f"{status} {field_name}:")
        if result.success:
            print(f"    值: {result.value}")
            print(f"    置信度: {result.confidence:.2f}")
        else:
            print(f"    错误: {result.error_message}")
        print()


def test_extraction_summary():
    """测试提取摘要"""
    print("=" * 60)
    print("测试提取摘要")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    results = matcher.extract_all_fields(
        "loan_contract",
        TEST_CONTRACT_TEXT,
        TEST_SECTIONS
    )
    
    summary = matcher.get_extraction_summary(results)
    
    print("提取摘要:")
    print(f"  总字段数: {summary['total_fields']}")
    print(f"  成功: {summary['successful']}")
    print(f"  失败: {summary['failed']}")
    print(f"  成功率: {summary['success_rate']:.1%}")
    print(f"  平均置信度: {summary['average_confidence']:.2f}")
    
    if summary['failed_fields']:
        print(f"  失败字段: {', '.join(summary['failed_fields'])}")
    print()


def test_without_sections():
    """测试不使用章节信息"""
    print("=" * 60)
    print("测试不使用章节信息")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    results = matcher.extract_all_fields(
        "loan_contract",
        TEST_CONTRACT_TEXT,
        sections=None  # 不提供章节信息
    )
    
    summary = matcher.get_extraction_summary(results)
    
    print("提取摘要（无章节信息）:")
    print(f"  成功: {summary['successful']}/{summary['total_fields']}")
    print(f"  成功率: {summary['success_rate']:.1%}")
    print(f"  平均置信度: {summary['average_confidence']:.2f}")
    print()


def test_custom_schema():
    """测试自定义 Schema"""
    print("=" * 60)
    print("测试自定义 Schema")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    # 创建自定义 Schema
    custom_schema = FieldSchema(
        name="contract_date",
        description="合同签署日期",
        field_type="date",
        extraction_method=ExtractionMethod.REGEX,
        patterns=[
            r'签署日期[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
        ],
        section_keywords=["签署日期"]
    )
    
    # 注册 Schema
    matcher.register_schema(custom_schema)
    
    # 提取
    result = matcher.extract_field(custom_schema, TEST_CONTRACT_TEXT)
    
    print(f"提取自定义字段: {custom_schema.name}")
    print(f"  成功: {result.success}")
    print(f"  值: {result.value}")
    print(f"  置信度: {result.confidence:.2f}")
    print()


def test_field_types():
    """测试不同字段类型的提取"""
    print("=" * 60)
    print("测试不同字段类型")
    print("=" * 60)
    print()
    
    matcher = TemplateMatcher()
    
    test_fields = [
        ("loan_amount", "金额类型"),
        ("loan_term", "字符串类型"),
        ("interest_rate", "利率类型"),
        ("start_date", "日期类型"),
        ("borrower", "Key-Value类型"),
    ]
    
    for field_name, field_desc in test_fields:
        schema = matcher.field_schemas.get(field_name)
        if schema:
            result = matcher.extract_field(schema, TEST_CONTRACT_TEXT, TEST_SECTIONS)
            status = "✓" if result.success else "✗"
            print(f"{status} {field_desc} ({field_name}):")
            if result.success:
                print(f"    值: {result.value}")
                print(f"    方法: {result.method.value}")
            print()


if __name__ == "__main__":
    print("\n")
    print("*" * 60)
    print("模板匹配引擎测试")
    print("*" * 60)
    print("\n")
    
    # 运行所有测试
    test_load_schemas()
    test_extract_single_field()
    test_extract_all_fields()
    test_extraction_summary()
    test_without_sections()
    test_custom_schema()
    test_field_types()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()
