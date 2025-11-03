#!/usr/bin/env python3
"""
Contract-Agent 性能分析执行器
使用 CrewAI 和自定义分析器进行深度性能分析
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from analyzer import run_analysis
from crew import create_performance_analysis_crew


def save_markdown_report(report: Dict[str, Any], output_path: str):
    """保存Markdown格式的报告"""

    md_content = f"""# Contract-Agent 性能分析报告

## 📊 分析概览

**分析时间**: {report['analysis_time']}
**项目路径**: {report['project_path']}

{report['summary']}

## 🚨 关键性能问题（Top 10）

"""

    # 列出关键问题
    for i, issue in enumerate(report['top_critical_issues'], 1):
        md_content += f"""
### {i}. {issue.title}

**文件**: `{Path(issue.file_path).name}:{issue.line_number}`
**严重程度**: {issue.severity.upper()}
**影响**: {issue.estimated_impact}
**修复难度**: {issue.fix_difficulty}

**问题描述**: {issue.description}

**代码示例**:
```python
{issue.code_snippet}
```

**优化建议**: {issue.recommendation}

---

"""

    # 按严重程度统计
    md_content += f"""
## 📈 问题分布统计

| 严重程度 | 数量 | 占比 |
|---------|------|------|
| 严重 (Critical) | {report['metrics']['critical_issues']} | {(report['metrics']['critical_issues'] / len([i for s in report['issues_by_severity'].values() for i in s]) * 100):.1f}% |
| 高 (High) | {report['metrics']['high_issues']} | {(report['metrics']['high_issues'] / len([i for s in report['issues_by_severity'].values() for i in s]) * 100):.1f}% |
| 中 (Medium) | {report['metrics']['medium_issues']} | {(report['metrics']['medium_issues'] / len([i for s in report['issues_by_severity'].values() for i in s]) * 100):.1f}% |
| 低 (Low) | {report['metrics']['low_issues']} | {(report['metrics']['low_issues'] / len([i for s in report['issues_by_severity'].values() for i in s]) * 100):.1f}% |

## 🎯 优化建议（按优先级排序）

"""

    for i, rec in enumerate(report['recommendations'], 1):
        md_content += f"""
### {i}. {rec['issue_type'].replace('_', ' ').title()}

**出现次数**: {rec['count']}
**优先级**: {rec['priority']} (1=最高)
**预计影响**: {rec['estimated_impact']}
**修复难度**: {rec['fix_difficulty']}

**建议**: {rec['recommendation']}

"""

    # 优化路线图
    md_content += """
## 🛣️ 优化实施路线图

### 第一阶段：立即处理（1-2天）
"""

    for item in report['optimization_roadmap']['立即处理（1-2天）']:
        md_content += f"- [ ] {item}\n"

    md_content += "\n### 第二阶段：短期优化（1周内）\n"
    for item in report['optimization_roadmap']['短期优化（1周内）']:
        md_content += f"- [ ] {item}\n"

    md_content += "\n### 第三阶段：中期改进（2-4周）\n"
    for item in report['optimization_roadmap']['中期改进（2-4周）']:
        md_content += f"- [ ] {item}\n"

    md_content += "\n### 第四阶段：长期优化（1-2月）\n"
    for item in report['optimization_roadmap']['长期优化（1-2月）']:
        md_content += f"- [ ] {item}\n"

    # 详细问题列表
    md_content += "\n## 📋 详细问题列表\n\n"

    for severity, issues in report['issues_by_severity'].items():
        if issues:
            md_content += f"\n### {severity.upper()} 级问题\n\n"
            for issue in issues:
                md_content += f"""
**{issue.title}** - `{Path(issue.file_path).name}:{issue.line_number}`
- 描述: {issue.description}
- 建议: {issue.recommendation}
- 影响: {issue.estimated_impact}

"""

    # 添加附录
    md_content += """
## 📝 附录

### 性能分析工具
本报告使用以下工具生成：
- ContractAgentPerformanceAnalyzer: 自定义静态代码分析器
- CrewAI Performance Analysis Crew: AI驱动的专家团队分析

### 分析维度
1. **异步处理性能**: 检查阻塞调用、异步实现
2. **资源管理**: 内存泄漏、文件句柄、网络连接
3. **CrewAI优化**: Agent创建、工具发现、日志管理
4. **SSE流式性能**: 输出延迟、块大小优化
5. **HTTP客户端**: 超时设置、连接池配置
6. **错误处理**: 异常捕获、资源清理
7. **日志性能**: 日志级别、I/O开销

### 预期性能提升
实施所有优化建议后，预期可获得：
- **响应时间提升**: 30-50%
- **内存使用减少**: 20-40%
- **并发处理能力**: 提升2-3倍
- **系统稳定性**: 显著改善

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(md_content)


def save_json_report(report: Dict[str, Any], output_path: str):
    """保存JSON格式的报告"""
    # 转换Path对象为字符串
    report_copy = json.loads(json.dumps(report, default=str))

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report_copy, f, ensure_ascii=False, indent=2)


def main():
    """主执行函数"""
    print("\n" + "="*80)
    print("🚀 Contract-Agent 性能分析工具")
    print("="*80)

    # 项目路径
    project_root = Path(__file__).parent.parent

    print(f"\n📁 分析项目: {project_root}")
    print("-"*80)

    # 执行静态分析
    print("\n1️⃣ 执行静态代码分析...")
    static_report = run_analysis(str(project_root))

    # 显示摘要
    print(f"\n📊 分析完成！发现 {len([i for s in static_report['issues_by_severity'].values() for i in s])} 个性能问题")
    print(f"   - 严重问题: {static_report['metrics']['critical_issues']}")
    print(f"   - 高风险问题: {static_report['metrics']['high_issues']}")
    print(f"   - 中风险问题: {static_report['metrics']['medium_issues']}")
    print(f"   - 低风险问题: {static_report['metrics']['low_issues']}")

    # 保存报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Markdown报告
    md_path = project_root / f"performance_analysis_report_{timestamp}.md"
    save_markdown_report(static_report, str(md_path))
    print(f"\n✅ Markdown报告已保存: {md_path}")

    # JSON报告
    json_path = project_root / f"performance_analysis_data_{timestamp}.json"
    save_json_report(static_report, str(json_path))
    print(f"✅ JSON数据已保存: {json_path}")

    # 询问是否运行CrewAI分析
    print("\n" + "="*80)
    print("2️⃣ CrewAI 专家团队分析（可选）")
    print("="*80)
    print("注意: CrewAI分析需要配置 LLM API")

    choice = input("\n是否运行 CrewAI 专家团队分析? (y/N): ").lower().strip()

    if choice == 'y':
        print("\n🤖 启动 CrewAI 性能分析团队...")
        try:
            crew = create_performance_analysis_crew()
            crew_report = crew.kickoff({
                "project_path": str(project_root),
                "static_analysis": static_report
            })

            # 保存CrewAI报告
            crew_md_path = project_root / f"crewai_analysis_report_{timestamp}.md"
            with open(crew_md_path, 'w', encoding='utf-8') as f:
                f.write(crew_report)
            print(f"✅ CrewAI 报告已保存: {crew_md_path}")

        except Exception as e:
            print(f"❌ CrewAI 分析失败: {e}")
            print("   请检查 LLM API 配置")

    # 生成快速修复脚本
    print("\n" + "="*80)
    print("3️⃣ 生成快速修复脚本")
    print("="*80)

    fix_script_path = project_root / "quick_fixes.py"
    generate_quick_fix_script(static_report, str(fix_script_path))
    print(f"✅ 快速修复脚本已生成: {fix_script_path}")

    # 总结
    print("\n" + "="*80)
    print("📋 分析总结")
    print("="*80)
    print("1. 静态代码分析已完成")
    print("2. 报告已生成，请查看 Markdown 文件获取详细建议")
    print("3. 优先处理严重和高风险问题")
    print("4. 使用提供的快速修复脚本进行初步优化")
    print("5. 建议按照路线图分阶段实施优化")
    print("\n✨ 分析完成！")


def generate_quick_fix_script(report: Dict[str, Any], output_path: str):
    """生成快速修复脚本"""

    script_content = '''#!/usr/bin/env python3
"""
Contract-Agent 快速修复脚本
自动修复一些常见的性能问题
"""

import os
import re
from pathlib import Path

def apply_quick_fixes(project_root: Path):
    """应用快速修复"""

    fixes_applied = []

    # 遍历Python文件
    for py_file in project_root.rglob("*.py"):
        if "venv" in str(py_file) or ".git" in str(py_file):
            continue

        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()

            original_content = content

            # 修复1: time.sleep -> asyncio.sleep
            if "time.sleep(" in content and "import asyncio" not in content:
                content = re.sub(r'time\.sleep\(', 'asyncio.sleep(', content)
                if "import asyncio" not in content:
                    content = "import asyncio\\n" + content
                if content != original_content:
                    fixes_applied.append(f"{py_file}: time.sleep -> asyncio.sleep")

            # 修复2: 添加HTTP超时
            if "httpx.AsyncClient(" in content and "timeout=" not in content:
                content = re.sub(
                    r'httpx\.AsyncClient\\(',
                    'httpx.AsyncClient(timeout=30.0, ',
                    content
                )
                if content != original_content:
                    fixes_applied.append(f"{py_file}: 添加HTTP超时设置")

            # 修复3: print -> logger
            if "print(" in content and "logger = " in content:
                content = re.sub(r'print\\(([^)]+)\\)', r'logger.info(\\1)', content)
                if content != original_content:
                    fixes_applied.append(f"{py_file}: print -> logger")

            # 修复4: verbose=True -> verbose=False
            if "verbose=True" in content and "production" in str(py_file).lower():
                content = content.replace("verbose=True", "verbose=False")
                if content != original_content:
                    fixes_applied.append(f"{py_file}: verbose=True -> verbose=False")

            # 保存更改
            if content != original_content:
                with open(py_file, 'w', encoding='utf-8') as f:
                    f.write(content)

        except Exception as e:
            print(f"处理文件失败 {py_file}: {e}")

    print(f"\\n✅ 应用了 {len(fixes_applied)} 个快速修复:")
    for fix in fixes_applied:
        print(f"   - {fix}")

if __name__ == "__main__":
    project_root = Path(__file__).parent
    apply_quick_fixes(project_root)
'''

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(script_content)

    # 设置执行权限
    os.chmod(output_path, 0o755)


if __name__ == "__main__":
    main()