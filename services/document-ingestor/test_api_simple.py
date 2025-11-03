#!/usr/bin/env python
"""
简单的 API 测试 - 逐步诊断
"""
import asyncio
import os
import sys

print("=" * 60)
print("简单 API 测试")
print("=" * 60)

# 1. 检查环境变量
print("\n1. 检查环境变量...")
api_key = os.getenv("DEEPSEEK_OCR_API_KEY", "sk-elvcyfvvvwobgkiusktyrgttojdeknqiawjolzuzuqfloypt")
api_url = os.getenv("DEEPSEEK_OCR_URL", "https://api.siliconflow.cn/v1")
print(f"   API URL: {api_url}")
print(f"   API Key: {api_key[:20]}...")

# 2. 测试基本导入
print("\n2. 测试基本导入...")
try:
    import httpx
    print("   ✅ httpx")
except Exception as e:
    print(f"   ❌ httpx: {e}")
    sys.exit(1)

try:
    from PIL import Image
    print("   ✅ PIL")
except Exception as e:
    print(f"   ❌ PIL: {e}")
    sys.exit(1)

# 3. 测试 API 连接
print("\n3. 测试 API 连接...")

async def test_connection():
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{api_url}/models",
                headers={"Authorization": f"Bearer {api_key}"}
            )
            print(f"   状态码: {response.status_code}")
            if response.status_code == 200:
                print("   ✅ API 连接成功")
                return True
            else:
                print(f"   ❌ API 错误: {response.text[:200]}")
                return False
    except Exception as e:
        print(f"   ❌ 连接失败: {e}")
        return False

result = asyncio.run(test_connection())

if not result:
    print("\n❌ API 连接失败")
    sys.exit(1)

# 4. 测试 OCR 客户端导入
print("\n4. 测试 OCR 客户端导入...")
try:
    # 添加父目录到路径
    sys.path.insert(0, os.path.dirname(__file__))
    from ocr_client import DeepSeekOCRClient
    print("   ✅ OCR 客户端导入成功")
except Exception as e:
    print(f"   ❌ 导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 5. 创建客户端实例
print("\n5. 创建客户端实例...")
try:
    client = DeepSeekOCRClient(
        base_url=api_url,
        api_key=api_key,
        model="deepseek-ai/DeepSeek-OCR",
        timeout=30
    )
    print("   ✅ 客户端创建成功")
except Exception as e:
    print(f"   ❌ 创建失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 6. 测试简单 OCR
print("\n6. 测试简单 OCR...")

async def test_ocr():
    try:
        from PIL import Image, ImageDraw
        from io import BytesIO
        import base64
        
        # 创建测试图片
        img = Image.new('RGB', (200, 100), color='white')
        draw = ImageDraw.Draw(img)
        draw.text((20, 30), "TEST 123", fill='black')
        
        # 转换为 bytes
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_data = img_bytes.getvalue()
        
        print(f"   图片大小: {len(img_data)} bytes")
        
        # 调用 OCR
        print("   发送 OCR 请求...")
        result = await client.recognize_text(
            img_data,
            prompt="Extract all text from this image.",
            max_tokens=100
        )
        
        print(f"   ✅ OCR 成功")
        print(f"   识别文本: {result.get('text', '')[:100]}")
        print(f"   置信度: {result.get('confidence', 0):.2f}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ OCR 失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await client.close()

result = asyncio.run(test_ocr())

print("\n" + "=" * 60)
if result:
    print("✅ 所有测试通过")
    print("=" * 60)
    sys.exit(0)
else:
    print("❌ 测试失败")
    print("=" * 60)
    sys.exit(1)
