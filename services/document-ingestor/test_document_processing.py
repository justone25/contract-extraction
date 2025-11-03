#!/usr/bin/env python3
"""
文档处理完整流程测试
验证从上传到处理的完整流程
"""
import asyncio
import httpx
import io
import sys
import os
from datetime import datetime

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

def create_test_file(filename: str, content: str) -> bytes:
    """创建测试文件"""
    if filename.endswith('.txt'):
        return content.encode('utf-8')
    elif filename.endswith('.pdf'):
        # 简单的 PDF 文件头（仅用于测试）
        return b'%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n>>\nendobj\n' + content.encode('utf-8')
    elif filename.endswith('.jpg'):
        # 简单的 JPEG 文件头（仅用于测试）
        return b'\xff\xd8\xff\xe0\x00\x10JFIF' + content.encode('utf-8')
    else:
        return content.encode('utf-8')

async def test_document_upload():
    """测试文档上传和处理的完整流程"""

    print("🧪 测试文档上传和处理流程")
    print("=" * 60)

    base_url = "http://localhost:8001"

    # 测试用例
    test_cases = [
        {
            "filename": "contract.pdf",
            "content": "借款合同\n甲方：张三\n乙方：李四\n借款金额：50000元\n借款日期：2024年01月01日",
            "business_id": "TEST001",
            "expected_method": "ocr_markdown_pdf"
        },
        {
            "filename": "contract.docx",
            "content": "担保合同\n甲方：A公司\n乙方：B公司\n担保金额：100000元\n保证期限：2年",
            "business_id": "TEST002",
            "expected_method": "doc_markdown_docx"
        },
        {
            "filename": "contract.jpg",
            "content": "抵押合同\n房产证号：12345\n抵押人：王五\n抵押权人：银行\n抵押金额：200000元",
            "business_id": "TEST003",
            "expected_method": "ocr_markdown_image"
        }
    ]

    async with httpx.AsyncClient(timeout=30.0) as client:
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n{i}. 测试文件: {test_case['filename']}")
            print(f"   业务ID: {test_case['business_id']}")

            # 创建测试文件
            file_content = create_test_file(test_case['filename'], test_case['content'])
            file_obj = io.BytesIO(file_content)

            # 准备上传数据
            files = {
                'file': (test_case['filename'], file_obj, 'application/octet-stream')
            }
            data = {
                'business_id': test_case['business_id'],
                'upload_user': 'test_user'
            }

            try:
                # 上传文档
                print("   📤 上传文档...")
                response = await client.post(
                    f"{base_url}/api/v1/upload",
                    files=files,
                    data=data
                )

                if response.status_code == 200:
                    result = response.json()
                    document_id = result.get('document_id')
                    print(f"   ✅ 上传成功，文档ID: {document_id}")
                    print(f"   📊 文件大小: {result.get('file_size')} 字节")
                    print(f"   📊 处理状态: {result.get('status')}")

                    # 查询文档信息
                    print("   🔍 查询文档详细信息...")
                    doc_response = await client.get(f"{base_url}/api/v1/document/{document_id}")

                    if doc_response.status_code == 200:
                        doc_info = doc_response.json()
                        print(f"   📋 文档类型: {doc_info.get('contract_type')}")
                        print(f"   📋 OCR置信度: {doc_info.get('ocr_confidence')}")
                        print(f"   📋 上传时间: {doc_info.get('upload_time')}")

                        # 获取下载链接
                        download_response = await client.get(f"{base_url}/api/v1/document/{document_id}/download")
                        if download_response.status_code == 200:
                            download_info = download_response.json()
                            print(f"   📥 下载链接: {download_info.get('file_url', 'N/A')}")
                        else:
                            print(f"   ❌ 获取下载链接失败: {download_response.status_code}")
                    else:
                        print(f"   ❌ 查询文档信息失败: {doc_response.status_code}")

                else:
                    print(f"   ❌ 上传失败: {response.status_code}")
                    print(f"   📋 错误信息: {response.text}")

            except httpx.TimeoutException:
                print("   ⏰ 请求超时")
            except Exception as e:
                print(f"   ❌ 处理异常: {e}")

            finally:
                file_obj.close()
                # 等待一下避免请求过快
                await asyncio.sleep(1)

async def test_service_components():
    """测试服务组件状态"""
    print("\n🔧 测试服务组件状态")
    print("=" * 40)

    # 测试存储组件
    try:
        from storage import MinIOStorage
        storage = MinIOStorage()
        print("   ✅ MinIO 存储组件正常")
    except Exception as e:
        print(f"   ❌ MinIO 存储组件异常: {e}")

    # 测试 OCR 客户端
    try:
        from ocr_client import get_ocr_client
        ocr_client = get_ocr_client()
        print("   ✅ OCR 客户端正常")
        print(f"   📡 OCR 服务地址: {ocr_client.base_url}")
    except Exception as e:
        print(f"   ❌ OCR 客户端异常: {e}")

    # 测试文档转换器
    try:
        from document_converter import DocumentConverter
        converter = DocumentConverter()
        print("   ✅ 文档转换器正常")

        # 检查 DOCX 支持
        try:
            import docx
            print("   ✅ python-docx 可用")
        except ImportError:
            print("   ⚠️  python-docx 不可用，使用回退方法")

    except Exception as e:
        print(f"   ❌ 文档转换器异常: {e}")

async def test_mcp_tools():
    """测试 MCP 工具"""
    print("\n🛠️  测试 MCP 工具")
    print("=" * 40)

    base_url = "http://localhost:8001"

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            # 列出可用工具
            response = await client.get(f"{base_url}/mcp/tools")
            if response.status_code == 200:
                tools = response.json()
                print("   ✅ MCP 工具接口正常")
                print(f"   🛠️  可用工具数量: {len(tools.get('tools', []))}")

                for tool in tools.get('tools', []):
                    print(f"   📋 - {tool.get('name')}: {tool.get('description', 'N/A')}")
            else:
                print(f"   ❌ MCP 工具接口异常: {response.status_code}")

        except Exception as e:
            print(f"   ❌ MCP 工具测试异常: {e}")

async def main():
    """主测试函数"""
    print("🔬 Document Ingestor 完整流程测试")
    print("=" * 60)
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 1. 测试服务组件
    await test_service_components()

    # 2. 测试 MCP 工具
    await test_mcp_tools()

    # 3. 测试文档上传和处理流程
    await test_document_upload()

    print("\n" + "=" * 60)
    print("🎯 测试完成")

    print("\n💡 后续建议:")
    print("1. 检查服务日志: tail -f /tmp/document-ingestor.log")
    print("2. 查看数据库中的文档记录")
    print("3. 测试通过 contract-agent 调用 document-ingestor")
    print("4. 验证文档内容是否正确提取和转换")

if __name__ == "__main__":
    asyncio.run(main())