#!/usr/bin/env python3
"""
Cloudflare Tunnel 诊断脚本
检查 MinIO 公网访问状态
"""
import asyncio
import httpx
import socket
import sys
from urllib.parse import urlparse

async def diagnose_cloudflare_tunnel():
    """诊断 Cloudflare Tunnel 状态"""

    print("🔍 开始诊断 Cloudflare Tunnel 状态...")
    print("=" * 60)

    # 测试目标 URL
    test_urls = [
        "https://minio.ljy.life",
        "https://minio.ljy.health",
        "http://localhost:9000",  # 本地 MinIO
        "https://minio.ljy.life/contracts/",
        "https://minio.ljy.life/minio/health/live"
    ]

    timeout = httpx.Timeout(10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        for url in test_urls:
            print(f"\n📡 测试 URL: {url}")
            try:
                # 解析域名
                parsed = urlparse(url)
                host = parsed.hostname
                port = parsed.port or (443 if parsed.scheme == 'https' else 80)

                print(f"   🌐 主机: {host}")
                print(f"   🔌 端口: {port}")

                # DNS 解析测试
                try:
                    ip_address = socket.gethostbyname(host)
                    print(f"   📍 IP 地址: {ip_address}")
                except socket.gaierror as e:
                    print(f"   ❌ DNS 解析失败: {e}")
                    continue

                # HTTP 请求测试
                response = await client.get(url, follow_redirects=False)
                print(f"   📊 状态码: {response.status_code}")
                print(f"   📋 响应头: {dict(response.headers)}")

                if response.status_code == 200:
                    print("   ✅ 连接成功")
                elif response.status_code == 530:
                    print("   ❌ Cloudflare 错误 530 - 源服务器连接失败")
                    print("   💡 可能原因:")
                    print("      - Cloudflare Tunnel 未运行")
                    print("      - 源服务器(MinIO)未启动")
                    print("      - Tunnel 配置错误")
                elif response.status_code == 404:
                    print("   ⚠️  404 - 路径不存在，但服务器可达")
                else:
                    print(f"   ⚠️  其他状态码: {response.status_code}")

            except httpx.TimeoutException:
                print("   ⏰ 请求超时")
            except httpx.ConnectError as e:
                print(f"   🔌 连接错误: {e}")
            except Exception as e:
                print(f"   ❌ 未知错误: {e}")

    print("\n" + "=" * 60)
    print("🔧 修复建议:")
    print("1. 检查 Cloudflare Tunnel 是否正在运行:")
    print("   cloudflared tunnel list")
    print()
    print("2. 检查 MinIO 服务是否启动:")
    print("   docker ps | grep minio")
    print()
    print("3. 如果 Tunnel 未运行，重新启动:")
    print("   cloudflared tunnel run <tunnel-name>")
    print()
    print("4. 临时解决方案：")
    print("   - 在配置中禁用 MINIO_PUBLIC_ENDPOINT")
    print("   - OCR 服务将使用 base64 编码传输图片")
    print()
    print("5. 永久解决方案：")
    print("   - 修复 Cloudflare Tunnel 配置")
    print("   - 或使用其他公网访问方案（如 frp、ngrok）")

async def test_minio_direct():
    """测试本地 MinIO 连接"""
    print("\n🏠 测试本地 MinIO 服务...")

    try:
        # 测试本地 MinIO
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get("http://localhost:9000/minio/health/live")
            if response.status_code == 200:
                print("   ✅ 本地 MinIO 服务正常")
            else:
                print(f"   ⚠️  本地 MinIO 状态: {response.status_code}")
    except Exception as e:
        print(f"   ❌ 本地 MinIO 连接失败: {e}")
        print("   💡 请检查 MinIO 容器是否运行")

if __name__ == "__main__":
    asyncio.run(diagnose_cloudflare_tunnel())
    asyncio.run(test_minio_direct())