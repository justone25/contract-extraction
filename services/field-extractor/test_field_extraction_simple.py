#!/usr/bin/env python
"""
简化的字段提取服务测试（不依赖 Milvus 和数据库）
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from field_extraction_service import (
    FieldExtractionService,
    FieldExtractionRequest,
    ConfidenceLevel
)
from template_matcher import TemplateMatcher
from value_normalizer import ValueNormalizer
from llm_extractor import LLMExtractor

# 测试合同文本
TEST_CONTRACT_TEXT = """
流动资金借款合同

合同编号: HT2024001

第一条 贷款金额
贷款金额为人民币壹佰万元整（¥1,000,000.00）

第二条 贷款期限
贷款期限为12个月，自2024年1月1日起至2024年12月31日止。

第三条 贷款利率
贷款年利率为5.5%，采用固定利率方式。

第四条 还款方式
还款方式为按月等额本息还款，每月20日为还款日。

第五条 担保方式
（一）保证担保
保证人：某某公司
保证方式：连带责任保证

第六条 借款人和贷款人
借款人：张三
身份证号：110101199001011234

贷款人：某某银行
统一社会信用代码：91110000MA001234XX

第七条 贷款用途
贷款用途：用于企业流动资金周转

签署日期：2024年1月1日
"""


async def test_template_extraction():
    """测试模板匹配提取"""
    print("=" * 60)
    print("测试 1: 模板匹配提取")
    print("=" * 60)
    print()
    
    try:
        # 创建服务（不使用向量检索）
        service = FieldExtractionService(
            template_matcher=TemplateMatcher(),
            value_normalizer=ValueNormalizer(),
            llm_extractor=LLMExtractor(),
            semantic_retriever=None  # 不使用向量检索
        )
        
        request = FieldExtractionRequest(
            document_id="TEST_DOC_001",
            field_name="loan_amount",
            field_description="贷款金额",
            field_type="amount",
            extraction_method="template",
            patterns=[r"贷款金额.*?([¥￥]?[\d,]+\.?\d*)"],
            use_vector_search=False
        )
        
        print(f"提取字段: {request.field_name}")
        result = await service.extract_field(request, TEST_CONTRACT_TEXT)
        
        print(f"✓ 成功: {result.success}")
        print(f"  原始文本: {result.raw_text}")
        print(f"  标准化值: {result.standardized_value}")
        print(f"  置信度: {result.confidence:.2f} ({result.confidence_level.value})")
        print(f"  需要确认: {result.needs_confirmation}")
        print()
        
        await service.close()
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()


async def test_llm_extraction():
    """测试 LLM 提取"""
    print("=" * 60)
    print("测试 2: LLM 提取")
    print("=" * 60)
    print()
    
    try:
        service = FieldExtractionService(
            template_matcher=TemplateMatcher(),
            value_normalizer=ValueNormalizer(),
            llm_extractor=LLMExtractor(),
            semantic_retriever=None
        )
        
        request = FieldExtractionRequest(
            document_id="TEST_DOC_001",
            field_name="borrower",
            field_description="借款人姓名",
            field_type="string",
            extraction_method="llm",
            use_vector_search=False
        )
        
        print(f"提取字段: {request.field_name}")
        result = await service.extract_field(request, TEST_CONTRACT_TEXT)
        
        print(f"✓ 成功: {result.success}")
        print(f"  值: {result.standardized_value}")
        print(f"  置信度: {result.confidence:.2f}")
        print(f"  推理: {result.reasoning}")
        print()
        
        await service.close()
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()


async def test_auto_extraction():
    """测试自动提取策略"""
    print("=" * 60)
    print("测试 3: 自动提取策略（批量）")
    print("=" * 60)
    print()
    
    try:
        service = FieldExtractionService(
            template_matcher=TemplateMatcher(),
            value_normalizer=ValueNormalizer(),
            llm_extractor=LLMExtractor(),
            semantic_retriever=None
        )
        
        # 定义字段
        fields = [
            ("loan_amount", "贷款金额", "amount", [r"贷款金额.*?([¥￥]?[\d,]+\.?\d*)"]),
            ("interest_rate", "贷款利率", "rate", [r"年利率.*?(\d+\.?\d*)%"]),
            ("loan_term", "贷款期限", "term", [r"贷款期限.*?(\d+)个月"]),
            ("borrower", "借款人姓名", "string", []),
        ]
        
        requests = [
            FieldExtractionRequest(
                document_id="TEST_DOC_001",
                field_name=name,
                field_description=desc,
                field_type=ftype,
                extraction_method="auto",
                patterns=patterns,
                use_vector_search=False
            )
            for name, desc, ftype, patterns in fields
        ]
        
        print(f"批量提取 {len(requests)} 个字段...")
        results = await service.extract_multiple_fields(requests, TEST_CONTRACT_TEXT)
        
        print(f"\n提取结果:")
        for result in results:
            status = "✓" if result.success else "✗"
            print(f"{status} {result.field_name}:")
            print(f"    值: {result.standardized_value}")
            print(f"    置信度: {result.confidence:.2f} ({result.confidence_level.value})")
            print(f"    方法: {result.extraction_method.value}")
        
        print(f"\n统计:")
        print(f"  成功: {sum(1 for r in results if r.success)}/{len(results)}")
        print(f"  高置信度: {sum(1 for r in results if r.confidence_level == ConfidenceLevel.HIGH)}/{len(results)}")
        print(f"  需要确认: {sum(1 for r in results if r.needs_confirmation)}/{len(results)}")
        print()
        
        await service.close()
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()


async def main():
    print("\n")
    print("*" * 60)
    print("字段提取服务测试（简化版 - 不依赖 Milvus）")
    print("*" * 60)
    print("\n")
    
    # 检查环境变量
    api_key = os.getenv("DEEPSEEK_OCR_API_KEY")
    if not api_key:
        print("❌ 错误: 未找到 DEEPSEEK_OCR_API_KEY 环境变量")
        return
    
    print(f"✓ API Key: {api_key[:20]}...")
    print()
    
    await test_template_extraction()
    await test_llm_extraction()
    await test_auto_extraction()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()


if __name__ == "__main__":
    asyncio.run(main())
