#!/usr/bin/env python
"""
测试 MCP 工具接口
"""
import asyncio
import sys
import os
import base64
import json

sys.path.insert(0, os.path.dirname(__file__))

from mcp_tools import get_mcp_server


async def test_list_tools():
    """测试列出工具"""
    print("=" * 60)
    print("测试列出 MCP 工具")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    request = {
        "jsonrpc": "2.0",
        "method": "tools/list",
        "id": 1
    }
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print(f"响应: {json.dumps(response, indent=2, ensure_ascii=False)}")
    print()
    
    if "result" in response:
        tools = response["result"]["tools"]
        print(f"✅ 找到 {len(tools)} 个工具:")
        for tool in tools:
            print(f"  - {tool['name']}: {tool['description']}")
        print()
    
    return response


async def test_document_ingest():
    """测试文档入库"""
    print("=" * 60)
    print("测试文档入库工具")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    # 创建测试文件
    test_content = """
流动资金借款合同

合同编号: HT2024TEST001

第一条 贷款金额
贷款金额为人民币壹佰万元整（¥1,000,000.00）

第二条 贷款期限
贷款期限为12个月，自2024年1月1日起至2024年12月31日止。

签署日期：2024年1月1日
""".encode('utf-8')
    
    # Base64 编码
    file_data_b64 = base64.b64encode(test_content).decode('utf-8')
    
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "document_ingest",
            "arguments": {
                "business_id": "BIZ_MCP_TEST_001",
                "file_data": file_data_b64,
                "filename": "test_contract.pdf",
                "contract_type": "loan_contract",
                "upload_user": "mcp_test_user"
            }
        },
        "id": 2
    }
    
    print("发送请求...")
    print(f"  业务编号: BIZ_MCP_TEST_001")
    print(f"  文件名: test_contract.pdf")
    print(f"  文件大小: {len(test_content)} bytes")
    print()
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print(f"响应: {json.dumps(response, indent=2, ensure_ascii=False)}")
    print()
    
    if "result" in response:
        content = json.loads(response["result"]["content"][0]["text"])
        if content.get("success"):
            print(f"✅ 文档入库成功")
            print(f"  文档 ID: {content['document_id']}")
            print(f"  合同类型: {content['contract_type']}")
            print(f"  文件路径: {content['file_path']}")
            print(f"  状态: {content['status']}")
            return content['document_id']
        else:
            print(f"❌ 文档入库失败: {content.get('message')}")
    elif "error" in response:
        print(f"❌ 错误: {response['error']['message']}")
    
    print()
    return None


async def test_document_query(document_id: str = None):
    """测试文档查询"""
    print("=" * 60)
    print("测试文档查询工具")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    if document_id:
        # 按文档 ID 查询
        print(f"查询文档: {document_id}")
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "document_query",
                "arguments": {
                    "document_id": document_id
                }
            },
            "id": 3
        }
    else:
        # 按业务编号查询
        print(f"查询业务: BIZ_MCP_TEST_001")
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "document_query",
                "arguments": {
                    "business_id": "BIZ_MCP_TEST_001"
                }
            },
            "id": 3
        }
    
    print()
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print(f"响应: {json.dumps(response, indent=2, ensure_ascii=False)}")
    print()
    
    if "result" in response:
        content = json.loads(response["result"]["content"][0]["text"])
        if content.get("success"):
            print(f"✅ 查询成功")
            print(f"  找到 {content.get('total', 1)} 个文档")
            for doc in content.get("documents", []):
                print(f"  - ID: {doc['id']}")
                print(f"    类型: {doc['contract_type']}")
                print(f"    状态: {doc['status']}")
        else:
            print(f"❌ 查询失败: {content.get('message')}")
    elif "error" in response:
        print(f"❌ 错误: {response['error']['message']}")
    
    print()


async def test_document_status(document_id: str):
    """测试文档状态检查"""
    print("=" * 60)
    print("测试文档状态检查工具")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "document_status",
            "arguments": {
                "document_id": document_id
            }
        },
        "id": 4
    }
    
    print(f"检查文档状态: {document_id}")
    print()
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    print(f"响应: {json.dumps(response, indent=2, ensure_ascii=False)}")
    print()
    
    if "result" in response:
        content = json.loads(response["result"]["content"][0]["text"])
        if content.get("success"):
            print(f"✅ 状态检查成功")
            print(f"  文档 ID: {content['document_id']}")
            print(f"  状态: {content['status']}")
            print(f"  OCR 置信度: {content['ocr_confidence']}")
            print(f"  处理完成: {content['processing_complete']}")
        else:
            print(f"❌ 状态检查失败: {content.get('message')}")
    elif "error" in response:
        print(f"❌ 错误: {response['error']['message']}")
    
    print()


async def test_error_handling():
    """测试错误处理"""
    print("=" * 60)
    print("测试错误处理")
    print("=" * 60)
    print()
    
    server = get_mcp_server()
    
    # 测试 1: 无效的方法
    print("1. 测试无效的方法...")
    request = {
        "jsonrpc": "2.0",
        "method": "invalid/method",
        "id": 5
    }
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    if "error" in response:
        print(f"  ✅ 正确返回错误: {response['error']['message']}")
    else:
        print(f"  ❌ 应该返回错误")
    print()
    
    # 测试 2: 缺少必需参数
    print("2. 测试缺少必需参数...")
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "document_ingest",
            "arguments": {
                "business_id": "TEST"
                # 缺少 file_data 和 filename
            }
        },
        "id": 6
    }
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    if "error" in response:
        print(f"  ✅ 正确返回错误: {response['error']['message']}")
    else:
        print(f"  ❌ 应该返回错误")
    print()
    
    # 测试 3: 无效的工具名
    print("3. 测试无效的工具名...")
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "invalid_tool",
            "arguments": {}
        },
        "id": 7
    }
    
    response_str = await server.handle_request(json.dumps(request))
    response = json.loads(response_str)
    
    if "error" in response:
        print(f"  ✅ 正确返回错误: {response['error']['message']}")
    else:
        print(f"  ❌ 应该返回错误")
    print()


async def main():
    """主测试函数"""
    print("\n")
    print("*" * 60)
    print("MCP 工具接口测试")
    print("*" * 60)
    print("\n")
    
    # 1. 列出工具
    await test_list_tools()
    
    # 2. 测试文档入库
    document_id = await test_document_ingest()
    
    if document_id:
        # 3. 测试文档查询（按 ID）
        await test_document_query(document_id)
        
        # 4. 测试文档查询（按业务编号）
        await test_document_query()
        
        # 5. 测试文档状态检查
        await test_document_status(document_id)
    
    # 6. 测试错误处理
    await test_error_handling()
    
    print("*" * 60)
    print("✅ 所有测试完成")
    print("*" * 60)
    print()


if __name__ == "__main__":
    asyncio.run(main())
