"""
Contract-Agent 专用性能分析器
深度分析代码性能问题
"""

import ast
import os
import re
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class PerformanceIssue:
    """性能问题数据结构"""
    file_path: str
    line_number: int
    issue_type: str
    severity: str  # critical, high, medium, low
    title: str
    description: str
    code_snippet: str
    recommendation: str
    estimated_impact: str
    fix_difficulty: str  # easy, medium, hard


class ContractAgentPerformanceAnalyzer:
    """Contract Agent 专用性能分析器"""

    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.issues: List[PerformanceIssue] = []
        self.metrics = {
            "total_files": 0,
            "files_with_issues": 0,
            "critical_issues": 0,
            "high_issues": 0,
            "medium_issues": 0,
            "low_issues": 0
        }

        # 定义关键性能指标
        self.async_patterns = [
            "async def", "await", "async with", "async for"
        ]

        self.blocking_patterns = [
            "time.sleep(", "subprocess.run(", "os.system(",
            ".decode(", ".encode(", "requests.", "urllib.request",
            "synchronous", "blocking"
        ]

        self.resource_patterns = [
            "open(", "file(", "Session(", "Connection(",
            "Cursor(", "connect("
        ]

        self.http_client_patterns = [
            "httpx.", "aiohttp.", "requests."
        ]

        self.logging_patterns = [
            "logger.debug", "logger.info", "logger.warning", "logger.error",
            "print("
        ]

    def analyze_project(self) -> Dict[str, Any]:
        """分析整个项目"""
        print(f"\n🔍 开始分析项目: {self.project_root}")
        print("-" * 80)

        # 获取所有Python文件
        python_files = self._get_python_files()
        self.metrics["total_files"] = len(python_files)

        print(f"📁 找到 {len(python_files)} 个Python文件")

        # 逐个分析文件
        for file_path in python_files:
            print(f"📄 分析文件: {file_path.relative_to(self.project_root)}")
            self._analyze_file(file_path)

        # 统计结果
        self._calculate_metrics()

        # 生成报告
        return self._generate_report()

    def _get_python_files(self) -> List[Path]:
        """获取所有Python文件"""
        python_files = []

        # 重点目录
        target_dirs = [
            "api", "agents", "tools", "mcp", "crew.py", "agent.py",
            "main.py", "config.py", "routes.py"
        ]

        for target in target_dirs:
            target_path = self.project_root / target
            if target_path.is_file() and target_path.suffix == ".py":
                python_files.append(target_path)
            elif target_path.is_dir():
                python_files.extend(target_path.rglob("*.py"))

        return sorted(set(python_files))

    def _analyze_file(self, file_path: Path):
        """分析单个文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 解析AST
            try:
                tree = ast.parse(content)
            except SyntaxError as e:
                self.issues.append(PerformanceIssue(
                    file_path=str(file_path),
                    line_number=e.lineno or 0,
                    issue_type="syntax_error",
                    severity="critical",
                    title="语法错误",
                    description=f"文件包含语法错误: {e.msg}",
                    code_snippet=self._get_code_snippet(content, e.lineno or 1),
                    recommendation="修复语法错误",
                    estimated_impact="高",
                    fix_difficulty="easy"
                ))
                return

            # 执行各种分析
            self._analyze_async_usage(content, tree, file_path)
            self._analyze_blocking_calls(content, tree, file_path)
            self._analyze_resource_management(content, tree, file_path)
            self._analyze_http_clients(content, tree, file_path)
            self._analyze_crewai_performance(content, tree, file_path)
            self._analyze_sse_performance(content, tree, file_path)
            self._analyze_memory_usage(content, tree, file_path)
            self._analyze_logging_performance(content, tree, file_path)
            self._analyze_error_handling(content, tree, file_path)

        except Exception as e:
            print(f"⚠️ 分析文件失败 {file_path}: {e}")

    def _analyze_async_usage(self, content: str, tree: ast.AST, file_path: Path):
        """分析异步使用情况"""
        # 检查同步函数中的异步操作
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 检查函数名称模式
                if any(keyword in node.name.lower() for keyword in ['request', 'fetch', 'query', 'call']):
                    if not isinstance(node, ast.AsyncFunctionDef):
                        self.issues.append(PerformanceIssue(
                            file_path=str(file_path),
                            line_number=node.lineno,
                            issue_type="sync_async_mismatch",
                            severity="high",
                            title="同步函数应使用异步",
                            description=f"函数 '{node.name}' 处理请求/查询但使用同步实现",
                            code_snippet=self._get_code_snippet(content, node.lineno),
                            recommendation="将函数改为异步实现，使用 async/await",
                            estimated_impact="高 - 可能阻塞事件循环",
                            fix_difficulty="medium"
                        ))

    def _analyze_blocking_calls(self, content: str, tree: ast.AST, file_path: Path):
        """分析阻塞调用"""
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            # 检查阻塞模式
            for pattern in self.blocking_patterns:
                if pattern in line:
                    # 检查是否在异步上下文中
                    in_async_context = self._is_in_async_context(content, i)
                    if not in_async_context and "time.sleep" in line:
                        self.issues.append(PerformanceIssue(
                            file_path=str(file_path),
                            line_number=i,
                            issue_type="blocking_call",
                            severity="high",
                            title="阻塞性调用",
                            description=f"在非异步上下文中使用阻塞性调用: {pattern}",
                            code_snippet=line.strip(),
                            recommendation="使用 asyncio.sleep 替代 time.sleep，或使用异步版本的其他调用",
                            estimated_impact="高 - 阻塞整个线程",
                            fix_difficulty="easy"
                        ))
                    elif pattern in ["requests.", "urllib.request"]:
                        self.issues.append(PerformanceIssue(
                            file_path=str(file_path),
                            line_number=i,
                            issue_type="blocking_http",
                            severity="high",
                            title="同步HTTP调用",
                            description=f"使用同步HTTP客户端: {pattern}",
                            code_snippet=line.strip(),
                            recommendation="使用 httpx 或 aiohttp 等异步HTTP客户端",
                            estimated_impact="高 - 阻塞网络请求",
                            fix_difficulty="medium"
                        ))

    def _analyze_resource_management(self, content: str, tree: ast.AST, file_path: Path):
        """分析资源管理"""
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            # 检查资源打开
            for pattern in self.resource_patterns:
                if pattern in line and "with " not in line:
                    # 检查是否有关闭操作
                    close_found = False
                    for j in range(i, min(i + 10, len(lines))):
                        if ".close()" in lines[j]:
                            close_found = True
                            break

                    if not close_found:
                        self.issues.append(PerformanceIssue(
                            file_path=str(file_path),
                            line_number=i,
                            issue_type="resource_leak",
                            severity="high",
                            title="资源泄漏风险",
                            description=f"资源可能未正确关闭: {pattern}",
                            code_snippet=line.strip(),
                            recommendation="使用 with 语句确保资源自动关闭",
                            estimated_impact="高 - 内存泄漏",
                            fix_difficulty="easy"
                        ))

    def _analyze_http_clients(self, content: str, tree: ast.AST, file_path: Path):
        """分析HTTP客户端配置"""
        # 检查超时设置
        httpx_usage = content.count("httpx.")
        timeout_usage = content.count("timeout=")

        if httpx_usage > 0 and timeout_usage == 0:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="missing_timeout",
                severity="high",
                title="HTTP请求缺少超时设置",
                description="使用httpx但未设置超时",
                code_snippet="httpx.AsyncClient(...)",
                recommendation="为所有HTTP请求添加timeout参数",
                estimated_impact="高 - 可能无限等待",
                fix_difficulty="easy"
            ))

        # 检查连接池配置
        if "httpx.AsyncClient" in content and "limits=" not in content:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="no_connection_pool",
                severity="medium",
                title="未配置连接池",
                description="httpx客户端未配置连接池限制",
                code_snippet="httpx.AsyncClient(...)",
                recommendation="配置limits参数以控制连接池大小",
                estimated_impact="中 - 可能耗尽连接",
                fix_difficulty="easy"
            ))

    def _analyze_crewai_performance(self, content: str, tree: ast.AST, file_path: Path):
        """分析CrewAI性能问题"""
        # 检查Agent创建
        if "Agent(" in content:
            # 检查是否每次请求都创建新Agent
            agent_creation_count = content.count("Agent(")
            if agent_creation_count > 1:
                self.issues.append(PerformanceIssue(
                    file_path=str(file_path),
                    line_number=0,
                    issue_type="multiple_agent_creation",
                    severity="high",
                    title="多次创建Agent实例",
                    description=f"代码中创建Agent实例 {agent_creation_count} 次",
                    code_snippet="Agent(...)",
                    recommendation="使用单例模式或缓存Agent实例",
                    estimated_impact="高 - 每次创建开销大",
                    fix_difficulty="medium"
                ))

        # 检查工具重复加载
        if "discover_all_tools" in content:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="tool_discovery_frequency",
                severity="medium",
                title="工具发现可能过于频繁",
                description="每次Agent创建都可能触发工具发现",
                code_snippet="await discover_all_tools()",
                recommendation="缓存工具发现结果，定期更新",
                estimated_impact="中 - 启动时间长",
                fix_difficulty="medium"
            ))

        # 检查verbose设置
        if "verbose=True" in content and "production" not in file_path.parent.name.lower():
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="excessive_logging",
                severity="low",
                title="CrewAI verbose模式",
                description="CrewAI使用verbose=True会产生大量日志",
                code_snippet="verbose=True",
                recommendation="生产环境设置verbose=False",
                estimated_impact="低 - 日志过多影响性能",
                fix_difficulty="easy"
            ))

    def _analyze_sse_performance(self, content: str, tree: ast.AST, file_path: Path):
        """分析SSE流式性能"""
        # 检查流式输出延迟
        if "await asyncio.sleep(" in content:
            lines = content.split('\n')
            for i, line in enumerate(lines, 1):
                if "await asyncio.sleep(" in line:
                    # 提取延迟时间
                    match = re.search(r'await asyncio\.sleep\(([^)]+)\)', line)
                    if match:
                        delay = match.group(1)
                        try:
                            delay_value = float(delay)
                            if delay_value > 0.1:
                                self.issues.append(PerformanceIssue(
                                    file_path=str(file_path),
                                    line_number=i,
                                    issue_type="excessive_delay",
                                    severity="medium",
                                    title="流式输出延迟过高",
                                    description=f"SSE流延迟设置为 {delay_value} 秒",
                                    code_snippet=line.strip(),
                                    recommendation="减少延迟到0.01-0.05秒以提高响应速度",
                                    estimated_impact="中 - 用户体验差",
                                    fix_difficulty="easy"
                                ))
                        except ValueError:
                            pass

        # 检查chunk大小
        if "chunk_size" in content:
            lines = content.split('\n')
            for i, line in enumerate(lines, 1):
                if "chunk_size" in line:
                    match = re.search(r'chunk_size\s*=\s*(\d+)', line)
                    if match:
                        chunk_size = int(match.group(1))
                        if chunk_size < 20:
                            self.issues.append(PerformanceIssue(
                                file_path=str(file_path),
                                line_number=i,
                                issue_type="small_chunk_size",
                                severity="low",
                                title="流式输出块过小",
                                description=f"chunk_size设置为 {chunk_size}，可能导致过多网络请求",
                                code_snippet=line.strip(),
                                recommendation="增加chunk_size到50-100以提高效率",
                                estimated_impact="低 - 网络开销增加",
                                fix_difficulty="easy"
                            ))

    def _analyze_memory_usage(self, content: str, tree: ast.AST, file_path: Path):
        """分析内存使用"""
        # 检查大对象创建
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                # 检查列表推导式
                if isinstance(node.func, ast.Name) and node.func.id == "list":
                    if hasattr(node, 'parent') and isinstance(node.parent, ast.For):
                        self.issues.append(PerformanceIssue(
                            file_path=str(file_path),
                            line_number=node.lineno,
                            issue_type="memory_inefficient",
                            severity="medium",
                            title="循环中创建列表",
                            description="在循环中创建列表可能导致内存问题",
                            code_snippet=self._get_code_snippet(content, node.lineno),
                            recommendation="使用生成器或预分配列表",
                            estimated_impact="中 - 内存使用增长",
                            fix_difficulty="medium"
                        ))

        # 检查全局变量累积
        if "conversations: dict = {}" in content:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="global_memory_leak",
                severity="high",
                title="全局字典内存泄漏",
                description="全局conversations字典无限增长",
                code_snippet="conversations: dict = {}",
                recommendation="实现会话清理机制，使用LRU缓存或定期清理",
                estimated_impact="高 - 内存持续增长",
                fix_difficulty="medium"
            ))

        # 检查工具结果缓存
        if "tools_results" in content and "tools_results = []" in content:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="cache_management",
                severity="medium",
                title="工具结果缓存管理",
                description="tools_results列表需要手动清理",
                code_snippet="agent.tools_results = []",
                recommendation="实现自动缓存清理机制",
                estimated_impact="中 - 内存累积",
                fix_difficulty="easy"
            ))

    def _analyze_logging_performance(self, content: str, tree: ast.AST, file_path: Path):
        """分析日志性能"""
        # 检查debug日志
        debug_count = content.count("logger.debug")
        if debug_count > 5:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="excessive_debug_logging",
                severity="low",
                title="过多的debug日志",
                description=f"文件中有 {debug_count} 处debug日志",
                code_snippet="logger.debug(...)",
                recommendation="生产环境减少debug日志，使用日志级别控制",
                estimated_impact="低 - I/O开销",
                fix_difficulty="easy"
            ))

        # 检查print语句
        print_count = content.count("print(")
        if print_count > 0:
            self.issues.append(PerformanceIssue(
                file_path=str(file_path),
                line_number=0,
                issue_type="using_print",
                severity="low",
                title="使用print而非logger",
                description=f"文件中有 {print_count} 处print语句",
                code_snippet="print(...)",
                recommendation="使用logger替代print",
                estimated_impact="低 - 日志管理困难",
                fix_difficulty="easy"
            ))

    def _analyze_error_handling(self, content: str, tree: ast.AST, file_path: Path):
        """分析错误处理性能"""
        # 检查裸露的except
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    self.issues.append(PerformanceIssue(
                        file_path=str(file_path),
                        line_number=node.lineno,
                        issue_type="bare_except",
                        severity="medium",
                        title="裸露的except子句",
                        description="使用except:可能捕获不该捕获的异常",
                        code_snippet=self._get_code_snippet(content, node.lineno),
                        recommendation="指定具体的异常类型",
                        estimated_impact="中 - 可能掩盖错误",
                        fix_difficulty="easy"
                    ))

        # 检查异常处理后的资源清理
        try_blocks = [n for n in ast.walk(tree) if isinstance(n, ast.Try)]
        for try_block in try_blocks:
            has_finally = any(isinstance(n, ast.Finally) for n in try_block.finalbody)
            has_except = len(try_block.handlers) > 0

            if not has_finally and has_except:
                # 检查except块中是否有资源清理
                needs_cleanup = False
                for node in ast.walk(try_block):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                        if node.func.id in ['open', 'file', 'Session']:
                            needs_cleanup = True
                            break

                if needs_cleanup:
                    self.issues.append(PerformanceIssue(
                        file_path=str(file_path),
                        line_number=try_block.lineno,
                        issue_type="missing_finally",
                        severity="medium",
                        title="缺少finally块",
                        description="try-except块可能缺少资源清理",
                        code_snippet=self._get_code_snippet(content, try_block.lineno),
                        recommendation="添加finally块或使用with语句",
                        estimated_impact="中 - 资源泄漏风险",
                        fix_difficulty="easy"
                    ))

    def _is_in_async_context(self, content: str, line_num: int) -> bool:
        """检查指定行是否在异步上下文中"""
        lines = content.split('\n')
        # 向上查找最近的函数定义
        for i in range(line_num - 1, max(0, line_num - 50), -1):
            if "async def " in lines[i]:
                return True
            elif "def " in lines[i] and "async def " not in lines[i]:
                return False
        return False

    def _get_code_snippet(self, content: str, line_num: int, context: int = 3) -> str:
        """获取代码片段"""
        lines = content.split('\n')
        start = max(0, line_num - context - 1)
        end = min(len(lines), line_num + context)

        snippet_lines = []
        for i in range(start, end):
            prefix = ">>> " if i == line_num - 1 else "    "
            snippet_lines.append(f"{prefix}{lines[i]}")

        return '\n'.join(snippet_lines)

    def _calculate_metrics(self):
        """计算统计指标"""
        files_with_issues = set()
        for issue in self.issues:
            files_with_issues.add(issue.file_path)

            if issue.severity == "critical":
                self.metrics["critical_issues"] += 1
            elif issue.severity == "high":
                self.metrics["high_issues"] += 1
            elif issue.severity == "medium":
                self.metrics["medium_issues"] += 1
            elif issue.severity == "low":
                self.metrics["low_issues"] += 1

        self.metrics["files_with_issues"] = len(files_with_issues)

    def _generate_report(self) -> Dict[str, Any]:
        """生成分析报告"""
        # 按严重程度排序问题
        sorted_issues = sorted(
            self.issues,
            key=lambda x: (
                {"critical": 0, "high": 1, "medium": 2, "low": 3}[x.severity],
                x.file_path,
                x.line_number
            )
        )

        # 分组问题
        issues_by_type = {}
        issues_by_severity = {
            "critical": [],
            "high": [],
            "medium": [],
            "low": []
        }

        for issue in sorted_issues:
            # 按类型分组
            if issue.issue_type not in issues_by_type:
                issues_by_type[issue.issue_type] = []
            issues_by_type[issue.issue_type].append(issue)

            # 按严重程度分组
            issues_by_severity[issue.severity].append(issue)

        # 生成优化建议
        recommendations = self._generate_recommendations(sorted_issues)

        return {
            "analysis_time": datetime.now().isoformat(),
            "project_path": str(self.project_root),
            "metrics": self.metrics,
            "summary": self._generate_summary(),
            "issues_by_severity": issues_by_severity,
            "issues_by_type": issues_by_type,
            "top_critical_issues": sorted_issues[:10],
            "recommendations": recommendations,
            "optimization_roadmap": self._generate_roadmap(sorted_issues)
        }

    def _generate_summary(self) -> str:
        """生成分析摘要"""
        total_issues = len(self.issues)
        critical_percent = (self.metrics["critical_issues"] / total_issues * 100) if total_issues > 0 else 0

        summary = f"""
## 性能分析摘要

### 发现的问题
- **总问题数**: {total_issues}
- **严重问题**: {self.metrics["critical_issues"]} ({critical_percent:.1f}%)
- **高风险问题**: {self.metrics["high_issues"]}
- **中风险问题**: {self.metrics["medium_issues"]}
- **低风险问题**: {self.metrics["low_issues"]}

### 影响范围
- **分析文件数**: {self.metrics["total_files"]}
- **存在问题文件**: {self.metrics["files_with_issues"]}
- **问题覆盖率**: {(self.metrics["files_with_issues"] / self.metrics["total_files"] * 100):.1f}%

### 关键发现
1. **异步处理**: 需要关注阻塞调用和异步实现
2. **资源管理**: 存在潜在的内存泄漏风险
3. **CrewAI优化**: Agent创建和工具发现可优化
4. **SSE性能**: 流式输出延迟可调整
5. **HTTP客户端**: 需要配置超时和连接池
"""
        return summary

    def _generate_recommendations(self, issues: List[PerformanceIssue]) -> List[Dict[str, Any]]:
        """生成优化建议"""
        recommendations = []

        # 按问题类型生成建议
        type_counts = {}
        for issue in issues:
            if issue.issue_type not in type_counts:
                type_counts[issue.issue_type] = 0
            type_counts[issue.issue_type] += 1

        # 排序并生成前10个建议
        sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:10]

        for issue_type, count in sorted_types:
            example = next((i for i in issues if i.issue_type == issue_type), None)
            if example:
                recommendations.append({
                    "priority": {"critical": 1, "high": 2, "medium": 3, "low": 4}[example.severity],
                    "issue_type": issue_type,
                    "count": count,
                    "description": example.description,
                    "recommendation": example.recommendation,
                    "estimated_impact": example.estimated_impact,
                    "fix_difficulty": example.fix_difficulty
                })

        return sorted(recommendations, key=lambda x: x["priority"])

    def _generate_roadmap(self, issues: List[PerformanceIssue]) -> Dict[str, List[str]]:
        """生成优化路线图"""
        roadmap = {
            "立即处理（1-2天）": [],
            "短期优化（1周内）": [],
            "中期改进（2-4周）": [],
            "长期优化（1-2月）": []
        }

        for issue in issues:
            if issue.severity == "critical":
                roadmap["立即处理（1-2天）"].append(
                    f"{issue.file_path}:{issue.line_number} - {issue.title}"
                )
            elif issue.severity == "high" and issue.fix_difficulty == "easy":
                roadmap["短期优化（1周内）"].append(
                    f"{issue.file_path}:{issue.line_number} - {issue.title}"
                )
            elif issue.severity == "high" or (issue.severity == "medium" and issue.fix_difficulty == "easy"):
                roadmap["中期改进（2-4周）"].append(
                    f"{issue.file_path}:{issue.line_number} - {issue.title}"
                )
            else:
                roadmap["长期优化（1-2月）"].append(
                    f"{issue.file_path}:{issue.line_number} - {issue.title}"
                )

        # 限制每个阶段的数量
        for phase in roadmap:
            if len(roadmap[phase]) > 10:
                roadmap[phase] = roadmap[phase][:10] + [f"... 还有 {len(roadmap[phase]) - 10} 个问题"]

        return roadmap


def run_analysis(project_root: str) -> Dict[str, Any]:
    """运行性能分析"""
    analyzer = ContractAgentPerformanceAnalyzer(project_root)
    return analyzer.analyze_project()