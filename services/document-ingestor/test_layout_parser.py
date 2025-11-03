#!/usr/bin/env python
"""
测试版式解析功能
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from layout_parser import LayoutParser, parse_contract_layout

# 测试合同文本
TEST_CONTRACT_TEXT = """
流动资金借款合同

合同编号: HT2024001

第一条 贷款金额
贷款金额为人民币壹佰万元整（¥1,000,000.00）

第二条 贷款期限
贷款期限为12个月，自2024年1月1日起至2024年12月31日止。

第三条 贷款利率
1. 贷款年利率为5.5%
2. 利率调整方式：固定利率

第四条 还款方式
1. 还款方式：按月等额本息还款
2. 首期还款日：2024年2月1日
3. 结息日：每月1日

第五条 担保方式
（一）保证担保
保证人：某某公司
保证方式：连带责任保证

（二）抵押担保
抵押物：不动产
抵押物地址：某某市某某区某某路123号

第六条 借款人和贷款人
1. 借款人：张三
   身份证号：110101199001011234
   
2. 贷款人：某某银行
   统一社会信用代码：91110000MA001234XX

第七条 其他约定事项
22.5 贷款用途：用于企业流动资金周转，不得用于股权投资、房地产等限制性领域。

签署日期：2024年1月1日
"""


def test_section_parsing():
    """测试章节解析"""
    print("=" * 60)
    print("测试章节解析")
    print("=" * 60)
    print()
    
    parser = LayoutParser()
    sections = parser.parse(TEST_CONTRACT_TEXT)
    
    print(f"解析到 {len(sections)} 个章节:")
    print()
    
    for section in sections:
        indent = "  " * (section.level - 1)
        print(f"{indent}[{section.number}] {section.title}")
        if section.content:
            preview = section.content[:50].replace('\n', ' ')
            print(f"{indent}    内容: {preview}...")
        print()
    
    return sections


def test_contract_type_identification():
    """测试合同类型识别"""
    print("=" * 60)
    print("测试合同类型识别")
    print("=" * 60)
    print()
    
    parser = LayoutParser()
    
    test_cases = [
        ("流动资金借款合同.pdf", TEST_CONTRACT_TEXT),
        ("担保合同.pdf", "保证合同\n保证人：某某公司"),
        ("抵押合同.pdf", "不动产抵押合同\n抵押物：房产"),
        ("借款凭证.pdf", "借款凭证\n借款金额：100万元"),
    ]
    
    for filename, text in test_cases:
        contract_type = parser.identify_contract_type(text, filename)
        print(f"文件名: {filename}")
        print(f"识别类型: {contract_type}")
        print()


def test_key_sections_extraction():
    """测试关键章节提取"""
    print("=" * 60)
    print("测试关键章节提取")
    print("=" * 60)
    print()
    
    parser = LayoutParser()
    key_sections = parser.extract_key_sections(TEST_CONTRACT_TEXT)
    
    print(f"提取到 {len(key_sections)} 个关键章节:")
    print()
    
    for section_name, content in key_sections.items():
        print(f"【{section_name}】")
        preview = content[:100].replace('\n', ' ')
        print(f"  {preview}...")
        print()


def test_section_map_generation():
    """测试章节映射表生成"""
    print("=" * 60)
    print("测试章节映射表生成")
    print("=" * 60)
    print()
    
    parser = LayoutParser()
    parser.parse(TEST_CONTRACT_TEXT)
    section_map = parser.generate_section_map()
    
    print(f"总章节数: {section_map['total_sections']}")
    print()
    print("章节映射表:")
    print()
    
    for section in section_map['sections'][:5]:  # 只显示前5个
        print(f"编号: {section['number']}")
        print(f"  标题: {section['title']}")
        print(f"  层级: {section['level']}")
        print(f"  位置: {section['start_pos']}-{section['end_pos']}")
        print(f"  父章节: {section['parent_number']}")
        print()


def test_parse_contract_layout():
    """测试完整的版式解析"""
    print("=" * 60)
    print("测试完整的版式解析")
    print("=" * 60)
    print()
    
    result = parse_contract_layout(TEST_CONTRACT_TEXT, "流动资金借款合同.pdf")
    
    print(f"合同类型: {result['contract_type']}")
    print(f"总章节数: {result['total_sections']}")
    print()
    
    print("章节列表:")
    for section in result['sections'][:5]:
        print(f"  [{section['number']}] {section['title']} (层级{section['level']})")
    print()
    
    print(f"关键章节: {', '.join(result['key_sections'].keys())}")
    print()


def test_section_search():
    """测试章节搜索"""
    print("=" * 60)
    print("测试章节搜索")
    print("=" * 60)
    print()
    
    parser = LayoutParser()
    parser.parse(TEST_CONTRACT_TEXT)
    
    keywords = ["贷款金额", "利率", "担保"]
    
    for keyword in keywords:
        sections = parser.find_sections_by_keyword(keyword)
        print(f"关键词 '{keyword}' 找到 {len(sections)} 个章节:")
        for section in sections:
            print(f"  [{section.number}] {section.title}")
        print()


if __name__ == "__main__":
    print("\n")
    print("*" * 60)
    print("版式解析功能测试")
    print("*" * 60)
    print("\n")
    
    # 运行所有测试
    test_section_parsing()
    test_contract_type_identification()
    test_key_sections_extraction()
    test_section_map_generation()
    test_parse_contract_layout()
    test_section_search()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()
