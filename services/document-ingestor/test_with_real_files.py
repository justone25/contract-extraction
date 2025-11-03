#!/usr/bin/env python3
"""
使用真实文件测试文档处理功能
"""
import asyncio
import httpx
import os
import sys
from datetime import datetime

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

async def test_real_file_upload():
    """使用真实文件测试上传和处理"""
    print("🧪 使用真实文件测试文档处理")
    print("=" * 60)

    base_url = "http://localhost:8001"

    # 测试文件
    test_files = [
        {
            "filename": "test_contract.docx",
            "business_id": "REAL_DOCX_001",
            "expected_type": "docx",
            "description": "真实 DOCX 文件测试"
        },
        {
            "filename": "test_contract.jpg",
            "business_id": "REAL_JPG_001",
            "expected_type": "jpg",
            "description": "真实 JPG 图片测试"
        }
    ]

    async with httpx.AsyncClient(timeout=60.0) as client:
        for i, test_case in enumerate(test_files, 1):
            print(f"\n{i}. {test_case['description']}")
            print(f"   文件: {test_case['filename']}")
            print(f"   业务ID: {test_case['business_id']}")

            if not os.path.exists(test_case['filename']):
                print(f"   ❌ 文件不存在: {test_case['filename']}")
                continue

            # 读取文件
            try:
                with open(test_case['filename'], 'rb') as f:
                    file_content = f.read()

                print(f"   📊 文件大小: {len(file_content)} 字节")

                # 准备上传
                files = {
                    'file': (test_case['filename'], file_content, 'application/octet-stream')
                }
                data = {
                    'business_id': test_case['business_id'],
                    'upload_user': 'test_user'
                }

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
                    print(f"   ✅ 上传成功")
                    print(f"   🆔 文档ID: {document_id}")
                    print(f"   📊 处理状态: {result.get('status')}")
                    print(f"   📋 合同类型: {result.get('contract_type')}")
                    print(f"   📋 文件大小: {result.get('file_size')} 字节")

                    # 等待处理完成
                    print("   ⏳ 等待文档处理完成...")
                    await asyncio.sleep(3)

                    # 查询文档信息
                    doc_response = await client.get(f"{base_url}/api/v1/document/{document_id}")
                    if doc_response.status_code == 200:
                        doc_info = doc_response.json()
                        print(f"   📋 处理后状态: {doc_info.get('status')}")
                        print(f"   📋 OCR置信度: {doc_info.get('ocr_confidence')}")
                        print(f"   📋 文件路径: {doc_info.get('file_path')}")

                        # 测试下载链接
                        try:
                            download_response = await client.get(f"{base_url}/api/v1/document/{document_id}/download")
                            if download_response.status_code == 200:
                                download_info = download_response.json()
                                print(f"   📥 下载链接状态: ✅")
                                file_url = download_info.get('file_url')
                                if file_url:
                                    print(f"   📥 公网URL: {file_url[:50]}...")
                                else:
                                    print("   📥 仅内网访问")
                            else:
                                print(f"   📥 下载链接状态: ❌ ({download_response.status_code})")
                        except Exception as e:
                            print(f"   📥 下载链接测试异常: {e}")

                else:
                    print(f"   ❌ 上传失败: {response.status_code}")
                    print(f"   📋 错误信息: {response.text}")

            except Exception as e:
                print(f"   ❌ 处理异常: {e}")

            finally:
                # 等待一下避免请求过快
                await asyncio.sleep(1)

async def test_duplicate_detection():
    """测试重复文件检测"""
    print("\n🔄 测试重复文件检测")
    print("=" * 40)

    base_url = "http://localhost:8001"
    filename = "test_contract.docx"
    business_id = "DUPLICATE_TEST_001"

    if not os.path.exists(filename):
        print(f"   ❌ 测试文件不存在: {filename}")
        return

    # 读取文件
    with open(filename, 'rb') as f:
        file_content = f.read()

    async with httpx.AsyncClient(timeout=30.0) as client:
        files = {
            'file': (filename, file_content, 'application/octet-stream')
        }
        data = {
            'business_id': business_id,
            'upload_user': 'test_user'
        }

        # 第一次上传
        print("   📤 第一次上传...")
        response1 = await client.post(f"{base_url}/api/v1/upload", files=files, data=data)

        if response1.status_code == 200:
            result1 = response1.json()
            doc1_id = result1.get('document_id')
            print(f"   ✅ 第一次上传成功: {doc1_id}")

            # 第二次上传相同文件
            print("   📤 第二次上传相同文件...")
            response2 = await client.post(f"{base_url}/api/v1/upload", files=files, data=data)

            if response2.status_code == 200:
                result2 = response2.json()
                doc2_id = result2.get('document_id')

                if doc1_id == doc2_id:
                    print(f"   ✅ 重复检测正常: 返回相同文档ID {doc2_id}")
                else:
                    print(f"   ❌ 重复检测异常: 第一次 {doc1_id}, 第二次 {doc2_id}")
            else:
                print(f"   ❌ 第二次上传失败: {response2.status_code}")
        else:
            print(f"   ❌ 第一次上传失败: {response1.status_code}")

async def main():
    """主函数"""
    print("🔬 使用真实文件测试 Document Ingestor")
    print("=" * 60)
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 1. 测试真实文件上传
    await test_real_file_upload()

    # 2. 测试重复文件检测
    await test_duplicate_detection()

    print("\n" + "=" * 60)
    print("🎯 真实文件测试完成")

    print("\n💡 后续检查:")
    print("1. 查看服务日志: tail -f /tmp/document-ingestor.log")
    print("2. 检查数据库中的文档记录")
    print("3. 验证 MinIO 中的文件存储")
    print("4. 测试通过其他服务调用 document-ingestor")

if __name__ == "__main__":
    asyncio.run(main())