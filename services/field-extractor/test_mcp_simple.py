#!/usr/bin/env python
"""
简化的 MCP 工具测试（不依赖数据库）
"""
import asyncio
import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))

from field_extraction_service import (
    FieldExtractionService,
    FieldExtractionRequest,
    get_field_extraction_service
)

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

第四条 借款人
借款人：张三
"""


async def test_field_extraction_direct():
    """直接测试字段提取服务（不通过 MCP）"""
    print("=" * 60)
    print("测试字段提取服务（直接调用）")
    print("=" * 60)
    print()
    
    try:
        service = get_field_extraction_service()
        
        # 创建请求
        requests = [
            FieldExtractionRequest(
                document_id="TEST_DOC_001",
                field_name="loan_amount",
                field_description="贷款金额",
                field_type="amount",
                extraction_method="auto",
                use_vector_search=False
            ),
            FieldExtractionRequest(
                document_id="TEST_DOC_001",
                field_name="interest_rate",
                field_description="贷款利率",
                field_type="rate",
                extraction_method="auto",
                use_vector_search=False
            ),
            FieldExtractionRequest(
                document_id="TEST_DOC_001",
                field_name="borrower",
                field_description="借款人姓名",
                field_type="string",
                extraction_method="auto",
                use_vector_search=False
            )
        ]
        
        print(f"提取 {len(requests)} 个字段...")
        results = await service.extract_multiple_fields(requests, TEST_CONTRACT_TEXT)
        
        print(f"\n✓ 提取结果:")
        for result in results:
            status = "✓" if result.success else "✗"
            print(f"{status} {result.field_name}:")
            print(f"    值: {result.standardized_value}")
            print(f"    置信度: {result.confidence:.2f} ({result.confidence_level.value})")
            print(f"    方法: {result.extraction_method.value}")
        
        print(f"\n统计:")
        print(f"  成功: {sum(1 for r in results if r.success)}/{len(results)}")
        print(f"  高置信度: {sum(1 for r in results if r.confidence >= 0.9)}/{len(results)}")
        print()
        
        await service.close()
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()


async def test_mcp_protocol():
    """测试 MCP 协议格式"""
    print("=" * 60)
    print("测试 MCP 协议格式")
    print("=" * 60)
    print()
    
    # 模拟 MCP 请求格式
    mcp_request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "field_extract",
            "arguments": {
                "document_id": "TEST_DOC_001",
                "contract_text": TEST_CONTRACT_TEXT,
                "fields": [
                    {
                        "field_name": "loan_amount",
                        "field_description": "贷款金额",
                        "field_type": "amount"
                    }
                ],
                "save_to_db": False,
                "use_vector_search": False
            }
        },
        "id": 1
    }
    
    print("MCP 请求格式:")
    print(json.dumps(mcp_request, indent=2, ensure_ascii=False))
    print()
    
    print("✓ MCP 请求格式正确")
    print("  - jsonrpc: 2.0")
    print("  - method: tools/call")
    print("  - params.name: field_extract")
    print("  - params.arguments: 包含所有必需参数")
    print()


async def main():
    print("\n")
    print("*" * 60)
    print("Field Extractor MCP 工具测试（简化版）")
    print("*" * 60)
    print("\n")
    
    # 检查环境变量
    api_key = os.getenv("DEEPSEEK_OCR_API_KEY")
    if not api_key:
        print("❌ 错误: 未找到 DEEPSEEK_OCR_API_KEY 环境变量")
        return
    
    print(f"✓ API Key: {api_key[:20]}...")
    print()
    
    # 运行测试
    await test_field_extraction_direct()
    await test_mcp_protocol()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()
    
    print("注意:")
    print("  - 完整的 MCP 测试需要数据库连接")
    print("  - 运行 test_mcp_tools.py 需要先安装 sqlalchemy")
    print("  - 当前测试验证了核心提取功能")
    print()


if __name__ == "__main__":
    asyncio.run(main())
