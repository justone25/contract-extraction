"""
测试文件上传功能
"""
import requests
import os
from io import BytesIO

# 服务地址
BASE_URL = "http://localhost:8001"


def test_health():
    """测试健康检查"""
    print("测试健康检查...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    print()


def test_upload_document():
    """测试上传文档"""
    print("测试上传文档...")
    
    # 创建一个测试文件
    test_content = b"This is a test PDF file content"
    test_file = BytesIO(test_content)
    
    files = {
        'file': ('test_contract.pdf', test_file, 'application/pdf')
    }
    
    data = {
        'business_id': 'BIZ20241029TEST001',
        'contract_type': 'loan_contract',
        'upload_user': 'test_user'
    }
    
    response = requests.post(
        f"{BASE_URL}/api/v1/upload",
        files=files,
        data=data
    )
    
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"文档ID: {result['document_id']}")
        print(f"业务编号: {result['business_id']}")
        print(f"合同类型: {result['contract_type']}")
        print(f"文件路径: {result['file_path']}")
        print(f"文件哈希: {result['file_hash']}")
        print(f"状态: {result['status']}")
        return result['document_id']
    else:
        print(f"错误: {response.text}")
        return None
    print()


def test_get_document(document_id):
    """测试获取文档信息"""
    print(f"测试获取文档信息: {document_id}...")
    response = requests.get(f"{BASE_URL}/api/v1/document/{document_id}")
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        print(f"响应: {response.json()}")
    else:
        print(f"错误: {response.text}")
    print()


def test_get_documents_by_business(business_id):
    """测试获取业务的所有文档"""
    print(f"测试获取业务的所有文档: {business_id}...")
    response = requests.get(f"{BASE_URL}/api/v1/documents/business/{business_id}")
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"总数: {result['total']}")
        print(f"文档列表: {result['documents']}")
    else:
        print(f"错误: {response.text}")
    print()


if __name__ == "__main__":
    print("=" * 60)
    print("Document Ingestor Service 测试")
    print("=" * 60)
    print()
    
    # 测试健康检查
    test_health()
    
    # 测试上传文档
    document_id = test_upload_document()
    
    if document_id:
        # 测试获取文档信息
        test_get_document(document_id)
        
        # 测试获取业务的所有文档
        test_get_documents_by_business('BIZ20241029TEST001')
    
    print("=" * 60)
    print("测试完成")
    print("=" * 60)
