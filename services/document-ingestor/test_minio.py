#!/usr/bin/env python
"""
测试 MinIO 连接
"""
import os
import sys
from minio import Minio
from io import BytesIO

print("=" * 60)
print("测试 MinIO 连接")
print("=" * 60)
print()

# MinIO 配置
MINIO_ENDPOINT = "localhost:9000"
MINIO_ACCESS_KEY = "minio"
MINIO_SECRET_KEY = "minio123"
MINIO_BUCKET = "contracts"

print(f"MinIO 配置:")
print(f"  Endpoint: {MINIO_ENDPOINT}")
print(f"  Access Key: {MINIO_ACCESS_KEY}")
print(f"  Bucket: {MINIO_BUCKET}")
print()

try:
    # 创建 MinIO 客户端
    print("1. 创建 MinIO 客户端...")
    client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=False
    )
    print("   ✅ 客户端创建成功")
    print()
    
    # 检查 bucket 是否存在
    print("2. 检查 bucket...")
    if client.bucket_exists(MINIO_BUCKET):
        print(f"   ✅ Bucket '{MINIO_BUCKET}' 存在")
    else:
        print(f"   ❌ Bucket '{MINIO_BUCKET}' 不存在")
        print(f"   创建 bucket...")
        client.make_bucket(MINIO_BUCKET)
        print(f"   ✅ Bucket 创建成功")
    print()
    
    # 测试上传文件
    print("3. 测试上传文件...")
    test_data = b"This is a test file for MinIO"
    test_file = BytesIO(test_data)
    
    object_name = "test/test_file.txt"
    client.put_object(
        MINIO_BUCKET,
        object_name,
        test_file,
        length=len(test_data),
        content_type="text/plain"
    )
    print(f"   ✅ 文件上传成功: {object_name}")
    print()
    
    # 测试下载文件
    print("4. 测试下载文件...")
    response = client.get_object(MINIO_BUCKET, object_name)
    downloaded_data = response.read()
    response.close()
    
    if downloaded_data == test_data:
        print(f"   ✅ 文件下载成功，内容匹配")
    else:
        print(f"   ❌ 文件内容不匹配")
    print()
    
    # 列出文件
    print("5. 列出 bucket 中的文件...")
    objects = client.list_objects(MINIO_BUCKET, prefix="test/", recursive=True)
    for obj in objects:
        print(f"   - {obj.object_name} ({obj.size} bytes)")
    print()
    
    # 删除测试文件
    print("6. 清理测试文件...")
    client.remove_object(MINIO_BUCKET, object_name)
    print(f"   ✅ 测试文件已删除")
    print()
    
    print("=" * 60)
    print("✅ MinIO 连接测试成功")
    print("=" * 60)
    print()
    print("MinIO 已准备就绪，可以启动服务！")
    print()
    
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
