#!/usr/bin/env python
"""
测试 Field Extractor MCP 工具
"""
import asyncio
import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))

from mcp_tools import get_mcp_server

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

第四条 借款人
借款人：张三
身份证号：110101199001011234

签署日期：2024年1月1日
"""


async def test_list_tools():
    """测试 listTools"""
    print("=" * 60)
    print("测试 1: listTools")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    # 构造请求
    request = {
        "jsonrpc": "2.0",
        "method": "tools/list",
        "id": 1
    }
    
    # 处理请求
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print("请求:")
    print(json.dumps(request, indent=2, ensure_ascii=False))
    print()
    
    print("响应:")
    print(json.dumps(response, indent=2, ensure_ascii=False))
    print()
    
    if "result" in response:
        tools = response["result"].get("tools", [])
        print(f"✓ 找到 {len(tools)} 个工具:")
        for tool in tools:
            print(f"  - {tool['name']}: {tool['description']}")
    else:
        print("✗ 错误:", response.get("error"))
    print()


async def test_field_extract():
    """测试 field_extract"""
    print("=" * 60)
    print("测试 2: field_extract")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    # 构造请求
    request = {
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
                        "field_type": "amount",
                        "extraction_method": "auto"
                    },
                    {
                        "field_name": "interest_rate",
                        "field_description": "贷款利率",
                        "field_type": "rate",
                        "extraction_method": "auto"
                    },
                    {
                        "field_name": "borrower",
                        "field_description": "借款人姓名",
                        "field_type": "string",
                        "extraction_method": "auto"
                    }
                ],
                "save_to_db": False,  # 测试时不保存到数据库
                "use_vector_search": False
            }
        },
        "id": 2
    }
    
    print("请求:")
    print(json.dumps(request, indent=2, ensure_ascii=False))
    print()
    
    # 处理请求
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print("响应:")
    print(json.dumps(response, indent=2, ensure_ascii=False))
    print()
    
    if "result" in response:
        result_data = response["result"]
        # MCP 响应格式：result.content[0].text 包含 JSON 字符串
        if "content" in result_data and len(result_data["content"]) > 0:
            result = json.loads(result_data["content"][0]["text"])
            print(f"✓ 提取结果:")
            print(f"  总字段数: {result['total_fields']}")
            print(f"  成功: {result['successful_fields']}")
            print(f"  高置信度: {result['high_confidence_fields']}")
            print(f"  需要确认: {result['needs_confirmation']}")
            print()
            
            print("  字段详情:")
            for field in result['fields']:
                status = "✓" if field['success'] else "✗"
                print(f"  {status} {field['field_name']}:")
                print(f"      值: {field['standardized_value']}")
            print(f"      置信度: {field['confidence']:.2f} ({field['confidence_level']})")
            print(f"      方法: {field['extraction_method']}")
            if field.get('reasoning'):
                print(f"      推理: {field['reasoning'][:80]}...")
    else:
        print("✗ 错误:", response.get("error"))
    print()


async def test_error_handling():
    """测试错误处理"""
    print("=" * 60)
    print("测试 3: 错误处理")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    # 测试缺少必需参数
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "field_extract",
            "arguments": {
                "document_id": "TEST_DOC_001"
                # 缺少 contract_text 和 fields
            }
        },
        "id": 3
    }
    
    print("请求（缺少必需参数）:")
    print(json.dumps(request, indent=2, ensure_ascii=False))
    print()
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print("响应:")
    print(json.dumps(response, indent=2, ensure_ascii=False))
    print()
    
    if "error" in response:
        print(f"✓ 正确返回错误:")
        print(f"  错误码: {response['error']['code']}")
        print(f"  错误信息: {response['error']['message']}")
    else:
        print("✗ 应该返回错误但没有")
    print()


async def test_invalid_method():
    """测试无效方法"""
    print("=" * 60)
    print("测试 4: 无效方法")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    request = {
        "jsonrpc": "2.0",
        "method": "invalid/method",
        "id": 4
    }
    
    print("请求（无效方法）:")
    print(json.dumps(request, indent=2, ensure_ascii=False))
    print()
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print("响应:")
    print(json.dumps(response, indent=2, ensure_ascii=False))
    print()
    
    if "error" in response:
        print(f"✓ 正确返回错误:")
        print(f"  错误码: {response['error']['code']}")
        print(f"  错误信息: {response['error']['message']}")
    else:
        print("✗ 应该返回错误但没有")
    print()


async def main():
    """主测试函数"""
    print("\n")
    print("*" * 60)
    print("Field Extractor MCP 工具测试")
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
    await test_list_tools()
    await test_field_extract()
    await test_error_handling()
    await test_invalid_method()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()


if __name__ == "__main__":
    asyncio.run(main())
