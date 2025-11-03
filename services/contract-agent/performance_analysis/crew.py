"""
Contract-Agent Performance Analysis Crew
使用 CrewAI 框架创建专门的性能分析团队
"""

from crewai import Agent, Crew, Task, Process
from crewai_tools import BaseTool
from typing import Type, List, Dict, Any
import ast
import os
import re
import json
from pathlib import Path
from datetime import datetime


# 自定义工具 - 代码分析器
class CodeAnalyzerTool(BaseTool):
    name: str = "CodeAnalyzer"
    description: str = "分析Python代码的性能问题，包括异步处理、内存使用、数据库查询等"

    def _run(self, file_path: str, analysis_type: str = "general") -> Dict[str, Any]:
        """分析指定文件的代码"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)
            analysis_result = {
                "file_path": file_path,
                "analysis_type": analysis_type,
                "issues": [],
                "metrics": {},
                "recommendations": []
            }

            # 根据分析类型进行不同的检查
            if analysis_type == "async":
                analysis_result.update(self._analyze_async(content, tree))
            elif analysis_type == "memory":
                analysis_result.update(self._analyze_memory(content, tree))
            elif analysis_type == "database":
                analysis_result.update(self._analyze_database(content, tree))
            elif analysis_type == "api":
                analysis_result.update(self._analyze_api_calls(content, tree))
            elif analysis_type == "architecture":
                analysis_result.update(self._analyze_architecture(content, tree))
            else:
                analysis_result.update(self._analyze_general(content, tree))

            return analysis_result

        except Exception as e:
            return {"error": str(e), "file_path": file_path}

    def _analyze_async(self, content: str, tree: ast.AST) -> Dict[str, Any]:
        """分析异步处理"""
        issues = []
        recommendations = []

        # 检查async/await使用
        async_functions = [node for node in ast.walk(tree) if isinstance(node, (ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith))]
        sync_functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]

        # 检查是否有同步函数应该使用异步
        for node in sync_functions:
            if 'request' in node.name.lower() or 'fetch' in node.name.lower():
                if not any(isinstance(parent, ast.AsyncFunctionDef) for parent in ast.walk(tree)):
                    issues.append({
                        "type": "potential_sync_blocker",
                        "line": node.lineno,
                        "message": f"函数 '{node.name}' 可能应该使用异步实现",
                        "severity": "medium"
                    })

        # 检查是否有阻塞调用
        blocking_patterns = ['time.sleep(', 'subprocess.run(', 'os.system(', '.decode(', '.encode(']
        for i, line in enumerate(content.split('\n'), 1):
            for pattern in blocking_patterns:
                if pattern in line and 'async' not in line:
                    issues.append({
                        "type": "blocking_call",
                        "line": i,
                        "message": f"发现潜在的阻塞调用: {pattern}",
                        "severity": "high"
                    })

        return {"issues": issues, "recommendations": recommendations}

    def _analyze_memory(self, content: str, tree: ast.AST) -> Dict[str, Any]:
        """分析内存使用"""
        issues = []
        recommendations = []

        # 检查大对象创建
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in ['list', 'dict', 'set']:
                        # 检查是否在循环中创建大对象
                        if hasattr(node, 'parent') and isinstance(node.parent, ast.For):
                            issues.append({
                                "type": "memory_leak_risk",
                                "line": node.lineno,
                                "message": f"在循环中创建 {node.func.id} 对象可能导致内存问题",
                                "severity": "medium"
                            })

        # 检查未关闭的资源
        resource_patterns = ['open(', 'file(', 'Session(', 'Connection(']
        for i, line in enumerate(content.split('\n'), 1):
            for pattern in resource_patterns:
                if pattern in line and 'with' not in line and 'finally' not in line:
                    issues.append({
                        "type": "resource_not_closed",
                        "line": i,
                        "message": f"资源可能未正确关闭: {pattern}",
                        "severity": "high"
                    })

        return {"issues": issues, "recommendations": recommendations}

    def _analyze_database(self, content: str, tree: ast.AST) -> Dict[str, Any]:
        """分析数据库查询"""
        issues = []
        recommendations = []

        # 检查SQL查询模式
        sql_patterns = ['SELECT *', 'WHERE', 'JOIN', 'INSERT INTO', 'UPDATE', 'DELETE FROM']
        for i, line in enumerate(content.split('\n'), 1):
            for pattern in sql_patterns:
                if pattern in line and 'SELECT *' in line:
                    issues.append({
                        "type": "inefficient_query",
                        "line": i,
                        "message": "使用 SELECT * 可能导致不必要的性能开销",
                        "severity": "medium"
                    })

        # 检查N+1查询问题
        if content.count('.query(') > content.count('.join('):
            issues.append({
                "type": "potential_n_plus_one",
                "line": 0,
                "message": "可能存在N+1查询问题",
                "severity": "high"
            })

        return {"issues": issues, "recommendations": recommendations}

    def _analyze_api_calls(self, content: str, tree: ast.AST) -> Dict[str, Any]:
        """分析API调用"""
        issues = []
        recommendations = []

        # 检查超时设置
        http_patterns = ['requests.get(', 'requests.post(', 'httpx.get(', 'httpx.post(', 'aiohttp.ClientSession']
        for i, line in enumerate(content.split('\n'), 1):
            for pattern in http_patterns:
                if pattern in line and 'timeout' not in line:
                    issues.append({
                        "type": "missing_timeout",
                        "line": i,
                        "message": f"HTTP调用缺少超时设置: {pattern}",
                        "severity": "high"
                    })

        # 检查重试机制
        if 'requests' in content and 'retry' not in content.lower():
            issues.append({
                "type": "no_retry_mechanism",
                "line": 0,
                "message": "HTTP调用缺少重试机制",
                "severity": "medium"
            })

        return {"issues": issues, "recommendations": recommendations}

    def _analyze_architecture(self, content: str, tree: ast.AST) -> Dict[str, Any]:
        """分析代码架构"""
        issues = []
        recommendations = []

        # 检查函数复杂度
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 计算函数的圈复杂度
                complexity = self._calculate_complexity(node)
                if complexity > 10:
                    issues.append({
                        "type": "high_complexity",
                        "line": node.lineno,
                        "message": f"函数 '{node.name}' 的圈复杂度过高: {complexity}",
                        "severity": "medium"
                    })

        # 检查类的大小
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                if len(methods) > 15:
                    issues.append({
                        "type": "large_class",
                        "line": node.lineno,
                        "message": f"类 '{node.name}' 的方法过多: {len(methods)}",
                        "severity": "low"
                    })

        return {"issues": issues, "recommendations": recommendations}

    def _analyze_general(self, content: str, tree: ast.AST) -> Dict[str, Any]:
        """通用分析"""
        issues = []
        recommendations = []

        # 检查异常处理
        try_blocks = [node for node in ast.walk(tree) if isinstance(node, ast.Try)]
        for try_block in try_blocks:
            if len(try_block.handlers) == 0:
                issues.append({
                    "type": "empty_except",
                    "line": try_block.lineno,
                    "message": "空的try块或缺少异常处理",
                    "severity": "medium"
                })

        # 检查日志记录
        if 'print(' in content:
            issues.append({
                "type": "using_print",
                "line": 0,
                "message": "使用print()而不是logger",
                "severity": "low"
            })

        return {"issues": issues, "recommendations": recommendations}

    def _calculate_complexity(self, node: ast.AST) -> int:
        """计算函数的圈复杂度"""
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity


# 定义专家代理
def create_performance_analysis_crew() -> Crew:
    """创建性能分析团队"""

    # 1. 性能分析专家
    performance_expert = Agent(
        role="性能分析专家",
        goal="识别和评估系统中的所有性能瓶颈，提供量化的性能问题分析",
        backstory="""你是一位资深的性能优化专家，拥有15年以上的系统性能调优经验。
        你精通Python性能分析工具，能够快速定位CPU、内存、I/O等性能瓶颈。
        你善于从系统整体角度分析性能问题，并提供切实可行的优化方案。""",
        verbose=True,
        allow_delegation=True,
        tools=[CodeAnalyzerTool()]
    )

    # 2. 代码架构专家
    architecture_expert = Agent(
        role="代码架构专家",
        goal="分析代码结构、设计模式和架构合理性，识别影响性能的架构问题",
        backstory="""你是一位经验丰富的软件架构师，精通各种设计模式和架构原则。
        你善于发现代码中的架构债务和设计缺陷，能够提供架构优化建议。
        你特别关注代码的可维护性、可扩展性和性能表现。""",
        verbose=True,
        allow_delegation=True,
        tools=[CodeAnalyzerTool()]
    )

    # 3. 异步处理专家
    async_expert = Agent(
        role="异步处理专家",
        goal="深入分析异步编程实现，识别阻塞操作和并发性能问题",
        backstory="""你是一位异步编程专家，精通Python的asyncio生态系统。
        你能够识别各种并发问题和阻塞操作，提供高效的异步解决方案。
        你特别关注事件循环、协程调度和资源竞争问题。""",
        verbose=True,
        allow_delegation=True,
        tools=[CodeAnalyzerTool()]
    )

    # 4. 数据库查询专家
    database_expert = Agent(
        role="数据库查询专家",
        goal="分析数据库操作和查询性能，识别慢查询和优化机会",
        backstory="""你是一位数据库性能优化专家，精通SQL优化和索引策略。
        你能够识别N+1查询、锁竞争、连接池等问题，提供查询优化方案。
        你特别关注数据库访问模式和资源利用效率。""",
        verbose=True,
        allow_delegation=True,
        tools=[CodeAnalyzerTool()]
    )

    # 5. 内存管理专家
    memory_expert = Agent(
        role="内存管理专家",
        goal="检查内存使用情况，识别内存泄漏和资源管理问题",
        backstory="""你是一位内存优化专家，精通Python内存管理和垃圾回收机制。
        你能够识别内存泄漏、大对象创建、缓存策略等问题。
        你特别关注内存使用效率和资源生命周期管理。""",
        verbose=True,
        allow_delegation=True,
        tools=[CodeAnalyzerTool()]
    )

    # 6. API调用专家
    api_expert = Agent(
        role="API调用专家",
        goal="分析服务间通信和外部API调用，优化网络请求和响应处理",
        backstory="""你是一位分布式系统专家，精通API设计和网络通信优化。
        你能够识别网络瓶颈、超时问题、重试策略等，提供API优化方案。
        你特别关注服务间的通信效率和错误处理策略。""",
        verbose=True,
        allow_delegation=True,
        tools=[CodeAnalyzerTool()]
    )

    # 创建任务
    # 任务1：全面代码扫描
    scan_task = Task(
        description="""全面扫描contract-agent服务的所有Python代码文件，包括：
        - main.py
        - api/目录下的所有文件
        - agents/目录下的所有文件
        - tools/目录下的所有文件
        - crew.py
        - config.py
        以及其他相关文件。

        识别所有潜在的性能问题，并进行初步分类和优先级评估。""",
        agent=performance_expert,
        expected_output="详细的代码扫描报告，包含发现的所有性能问题列表"
    )

    # 任务2：异步处理深度分析
    async_analysis_task = Task(
        description="""深度分析contract-agent中的异步处理实现：
        1. 检查所有async/await的使用是否正确
        2. 识别可能阻塞事件循环的同步操作
        3. 分析协程的并发性能
        4. 检查asyncio的最佳实践应用
        5. 评估异步上下文管理器的使用

        重点关注CrewAI agents之间的协调是否高效。""",
        agent=async_expert,
        expected_output="异步处理分析报告，包含具体的性能瓶颈和优化建议"
    )

    # 任务3：数据库和存储性能分析
    db_analysis_task = Task(
        description="""分析数据库访问和存储操作：
        1. 检查所有数据库查询是否优化
        2. 识别潜在的N+1查询问题
        3. 分析连接池配置和使用
        4. 检查事务处理是否高效
        5. 评估缓存策略的使用

        如果使用NoSQL或向量数据库，也需要进行相应分析。""",
        agent=database_expert,
        expected_output="数据库性能分析报告，包含慢查询和优化方案"
    )

    # 任务4：内存和资源管理分析
    memory_analysis_task = Task(
        description="""分析内存使用和资源管理：
        1. 识别内存泄漏风险点
        2. 检查大对象的创建和释放
        3. 分析缓存占用情况
        4. 检查文件句柄、网络连接等资源管理
        5. 评估垃圾回收的影响""",
        agent=memory_expert,
        expected_output="内存管理分析报告，包含内存优化建议"
    )

    # 任务5：API调用和网络通信分析
    api_analysis_task = Task(
        description="""分析API调用和网络通信：
        1. 检查所有HTTP/HTTPS请求的配置
        2. 分析超时设置和重试策略
        3. 评估API响应处理效率
        4. 检查并发请求的处理
        5. 分析服务间通信的瓶颈""",
        agent=api_expert,
        expected_output="API调用优化报告，包含网络性能改进方案"
    )

    # 任务6：架构和设计模式分析
    architecture_analysis_task = Task(
        description="""分析代码架构和设计模式：
        1. 评估整体架构的合理性
        2. 检查类的职责是否单一
        3. 分析函数的复杂度和可维护性
        4. 评估模块间的耦合度
        5. 检查是否遵循SOLID原则""",
        agent=architecture_expert,
        expected_output="架构分析报告，包含设计改进建议"
    )

    # 任务7：综合性能报告生成
    report_task = Task(
        description="""整合所有专家的分析结果，生成综合性能分析报告：
        1. 汇总所有发现的性能问题
        2. 按严重程度对问题进行优先级排序
        3. 提供具体的优化实施方案
        4. 估算每个优化方案的预期收益
        5. 制定分阶段的优化路线图

        报告格式要求：
        - 问题概述
        - 详细问题列表（包含文件位置、行号、严重程度）
        - 优化建议（包含代码示例）
        - 实施计划
        - 预期性能提升""",
        agent=performance_expert,
        expected_output="完整的性能分析报告文档"
    )

    # 创建团队
    crew = Crew(
        agents=[
            performance_expert,
            architecture_expert,
            async_expert,
            database_expert,
            memory_expert,
            api_expert
        ],
        tasks=[
            scan_task,
            async_analysis_task,
            db_analysis_task,
            memory_analysis_task,
            api_analysis_task,
            architecture_analysis_task,
            report_task
        ],
        process=Process.sequential,
        verbose=True
    )

    return crew


# 主执行函数
def run_performance_analysis():
    """执行性能分析"""
    print("=" * 80)
    print("Contract-Agent 性能分析团队启动")
    print("=" * 80)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    # 设置目标路径
    target_path = "/Users/littlecarp/Desktop/toy-project/temp/mxbm/app/contract-extraction/services/contract-agent"

    # 创建团队
    crew = create_performance_analysis_crew()

    # 执行分析
    try:
        result = crew.kickoff({
            "target_path": target_path,
            "analysis_scope": [
                "main.py",
                "api/",
                "agents/",
                "tools/",
                "crew.py",
                "config.py",
                "mcp/"
            ]
        })

        # 保存报告
        report_path = f"{target_path}/performance_analysis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(result)

        print("\n" + "=" * 80)
        print(f"分析完成！报告已保存至: {report_path}")
        print("=" * 80)

        return result

    except Exception as e:
        print(f"分析过程中出现错误: {str(e)}")
        raise e


if __name__ == "__main__":
    run_performance_analysis()