#!/usr/bin/env python3
"""
Contract-Agent 性能分析执行脚本
"""

import os
import sys
from datetime import datetime
from pathlib import Path

# 添加父目录到Python路径
sys.path.append(str(Path(__file__).parent.parent))

from crew import run_performance_analysis


def main():
    """主函数"""
    print("\n🚀 启动 Contract-Agent 性能分析...")
    print(f"📅 分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 80)

    try:
        # 执行性能分析
        report = run_performance_analysis()

        # 打印摘要
        print("\n" + "=" * 80)
        print("📊 性能分析摘要")
        print("=" * 80)

        # 这里可以添加报告摘要生成逻辑

        print("\n✅ 分析完成！")

    except Exception as e:
        print(f"\n❌ 分析失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()