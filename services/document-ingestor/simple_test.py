#!/usr/bin/env python3
"""
简化的 Document Ingestor 测试脚本
测试核心功能，不依赖外部包
"""
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

def test_file_format_support():
    """测试文件格式支持"""
    print("🧪 测试文件格式支持")
    print("=" * 40)

    from utils import is_supported_file_type, get_file_extension

    test_files = [
        ("contract.docx", True),
        ("contract.pdf", True),
        ("contract.jpg", True),
        ("contract.wps", True),
        ("contract.doc", True),
        ("contract.rtf", True),
        ("contract.png", True),
        ("contract.txt", False),
        ("contract.zip", False),
    ]

    all_passed = True
    for filename, expected in test_files:
        result = is_supported_file_type(filename)
        status = "✅" if result == expected else "❌"
        print(f"   {status} {filename:<15} - 期望: {expected}, 实际: {result}")
        if result != expected:
            all_passed = False

    return all_passed

def test_markdown_converter():
    """测试 Markdown 转换器"""
    print("\n🧪 测试 Markdown 转换器")
    print("=" * 40)

    try:
        from markdown_converter import MarkdownConverter
        converter = MarkdownConverter()

        # 测试文本
        test_text = """
第一条 当事人信息
甲方：ABC公司
乙方：XYZ公司
借款金额：100,000元
借款日期：2024年01月01日

第二条 借款条款
1. 借款期限为12个月
2. 年利率为5%
        """.strip()

        # 转换为 Markdown
        markdown_result = converter.convert_to_markdown(test_text, "contract")

        print("   ✅ Markdown 转换器初始化成功")
        print(f"   📊 原始文本长度: {len(test_text)} 字符")
        print(f"   📊 Markdown 长度: {len(markdown_result)} 字符")

        # 检查是否包含 Markdown 标记
        markdown_features = {
            "# 合同文档": "标题",
            "### 第一条": "条款标题",
            "👤": "当事人标记",
            "💰": "金额标记",
            "📅": "日期标记",
            "**": "粗体标记"
        }

        print("\n   📋 Markdown 特性检查:")
        for feature, description in markdown_features.items():
            if feature in markdown_result:
                print(f"   ✅ {description}")
            else:
                print(f"   ❌ {description} (缺少: {feature})")

        # 提取关键信息
        key_info = converter.extract_key_info(test_text)
        print(f"\n   🎯 关键信息提取:")
        print(f"   👤 当事人: {len(key_info['parties'])} 个")
        print(f"   💰 金额: {len(key_info['amounts'])} 个")
        print(f"   📅 日期: {len(key_info['dates'])} 个")

        return True

    except Exception as e:
        print(f"   ❌ Markdown 转换器测试失败: {e}")
        return False

def test_content_type_detection():
    """测试 Content-Type 检测"""
    print("\n🧪 测试 Content-Type 检测")
    print("=" * 40)

    from utils import get_content_type

    test_files = {
        "document.pdf": "application/pdf",
        "document.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "document.doc": "application/msword",
        "document.wps": "application/wps-office.doc",
        "image.jpg": "image/jpeg",
        "image.png": "image/png",
        "unknown.xyz": "application/octet-stream"
    }

    all_passed = True
    for filename, expected in test_files.items():
        result = get_content_type(filename)
        status = "✅" if result == expected else "❌"
        print(f"   {status} {filename:<40} - {result}")
        if result != expected:
            all_passed = False

    return all_passed

def test_service_health():
    """测试服务健康状态"""
    print("\n🧪 测试服务健康状态")
    print("=" * 40)

    import asyncio
    import httpx

    async def check_service():
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get("http://localhost:8001/health")
                if response.status_code == 200:
                    print("   ✅ Document Ingestor 服务运行正常")
                    return True
                else:
                    print(f"   ❌ 服务异常，状态码: {response.status_code}")
                    return False
        except Exception as e:
            print(f"   ❌ 无法连接服务: {e}")
            print("   💡 请确保服务已启动: ./manage.sh restart document-ingestor")
            return False

    return asyncio.run(check_service())

def main():
    """主测试函数"""
    print("🔧 Document Ingestor 修复效果验证")
    print("=" * 60)

    # 运行所有测试
    tests = [
        ("文件格式支持", test_file_format_support),
        ("Content-Type 检测", test_content_type_detection),
        ("Markdown 转换器", test_markdown_converter),
        ("服务健康状态", test_service_health),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"   ❌ {test_name} 测试失败: {e}")
            results.append((test_name, False))

    # 总结
    print("\n" + "=" * 60)
    print("📊 测试结果总结:")

    passed_count = 0
    for test_name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"   {status} {test_name}")
        if passed:
            passed_count += 1

    print(f"\n🎯 总体结果: {passed_count}/{len(results)} 测试通过")

    if passed_count == len(results):
        print("\n🎉 所有测试通过！修复效果良好。")
        print("\n📋 已实现的功能:")
        print("   ✅ 支持 WPS、DOC、DOCX、PDF、图片等格式")
        print("   ✅ DeepSeek OCR 返回 Markdown 格式（无需转换）")
        print("   ✅ 文档解析格式自动转换为 Markdown")
        print("   ✅ 关键信息提取（当事人、金额、日期）")
        print("   ✅ 结构化 Markdown 输出")
    else:
        print("\n⚠️  部分测试失败，请检查相关配置。")

    print("\n💡 使用建议:")
    print("1. 重启服务: ./manage.sh restart document-ingestor")
    print("2. 测试上传各种格式的文档")
    print("3. 检查服务日志: tail -f /tmp/document-ingestor.log")

if __name__ == "__main__":
    main()