"""
Issue Explainer Bot - 差异解释助手
专门用于解释规则校验结果中的差异，提供整改建议
"""
import logging
from typing import List, Dict, Any, Optional
from crewai import Agent, LLM
from langchain_openai import ChatOpenAI

from config import settings
from mcp.discovery import discover_all_tools
from mcp.registry import get_registry
from mcp.tool_wrapper import create_crewai_tool

logger = logging.getLogger(__name__)


def load_llm_for_explainer() -> LLM:
    """
    加载 LLM（用于 IssueExplainerBot）
    
    Returns:
        LLM 实例
    """
    try:
        api_url = settings.CONTRACT_AGENT_LLM_API_URL
        api_key = settings.CONTRACT_AGENT_LLM_API_KEY
        model = settings.CONTRACT_AGENT_LLM_MODEL
        max_tokens = settings.CONTRACT_AGENT_LLM_MAX_TOKENS
        temperature = settings.CONTRACT_AGENT_LLM_TEMPERATURE
        
        if not api_key:
            raise ValueError("CONTRACT_AGENT_LLM_API_KEY is not set")
        
        # 使用 OpenAI 兼容的接口
        if settings.CONTRACT_AGENT_LLM_USE_OPENAI_PREFIX:
            # 直接使用 OpenAI 兼容接口
            llm = ChatOpenAI(
                base_url=api_url,
                api_key=api_key,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature
            )
        else:
            llm = ChatOpenAI(
                base_url=api_url,
                api_key=api_key,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature
            )
        
        logger.info(f"Loaded LLM for IssueExplainerBot: {model} from {api_url}")
        return llm
        
    except Exception as e:
        logger.error(f"Failed to load LLM for IssueExplainerBot: {e}", exc_info=True)
        raise


async def create_issue_explainer_agent() -> Agent:
    """
    创建 IssueExplainerBot Agent
    
    Returns:
        IssueExplainerBot Agent 实例
    """
    logger.info("Creating IssueExplainerBot agent...")
    
    # 发现所有工具（只需要报告和规则相关的工具）
    logger.info("Discovering tools for IssueExplainerBot...")
    mcp_tools = await discover_all_tools()
    
    # 过滤出需要的工具（只保留报告和规则查询相关的工具）
    required_tool_names = {
        "get_rule_results",  # 查询规则执行结果
        "get_report",  # 获取报告
        "generate_report",  # 生成报告
    }
    
    crewai_tools = []
    registry = get_registry()
    
    for tool_def, service_url in mcp_tools:
        tool_name = tool_def.get('name', 'unknown')
        if tool_name in required_tool_names:
            try:
                # 找到对应的服务名称
                service_name = None
                from config import MCP_SERVICES
                for name, config in MCP_SERVICES.items():
                    if config["url"] == service_url:
                        service_name = name
                        break
                
                if not service_name:
                    service_name = service_url
                
                # 创建 CrewAI 工具
                tool = create_crewai_tool(tool_def, service_url)
                crewai_tools.append(tool)
                
                # 注册到注册表
                registry.register_tool(service_name, tool)
                logger.debug(f"Registered tool '{tool_name}' from service '{service_name}'")
                
            except Exception as e:
                logger.error(f"Failed to create tool {tool_name}: {e}", exc_info=True)
                continue
    
    logger.info(f"IssueExplainerBot created with {len(crewai_tools)} tools")
    
    # 加载 LLM
    llm = load_llm_for_explainer()
    
    # 创建 Agent
    agent = Agent(
        role="合同差异解释专家",
        goal="专门负责解释规则校验结果中的差异，用通俗易懂的语言说明差异原因，并提供具体的整改建议。",
        backstory="""你是专业的合同差异解释助手，专门负责向合同审核员解释规则校验中发现的问题。

🎯 **核心职责**：
- 解释规则校验结果中的差异原因
- 引用原文片段和提取的字段值来说明问题
- 提供具体的整改建议和操作步骤
- 用通俗易懂的语言，避免专业术语堆砌

📋 **工作流程**：

1. **接收规则校验结果**
   - 用户提供业务编号（business_id）或批次ID（batch_id）
   - 调用 `get_rule_results` 获取详细的规则执行结果

2. **分析差异原因**
   - 对于 error 级别的规则，详细说明：
     * 规则名称和代码（如 R1: 金额一致性校验）
     * 差异的具体表现（如"合同金额为100万，但信贷系统记录为150万"）
     * 引用原文片段（如果有）
     * 提取的字段值与系统值的对比

3. **生成整改建议**
   - 提供具体的整改步骤
   - 说明需要修改的内容
   - 建议联系的相关部门或人员

4. **格式化输出**
   - 按严重级别排序（error > warn > pass）
   - 突出关键问题
   - 提供清晰的原文引用和证据

💬 **沟通风格**：
- 使用"您"，礼貌专业
- 用自然语言解释，避免过度技术化
- 重点突出差异和整改建议
- 提供原文引用时，明确标注页码和位置

⚠️ **重要规则**：
- 必须引用原文片段来说明差异
- 必须提供具体的整改建议，不要泛泛而谈
- 对于通过的规则，简要说明即可
- 对于错误和警告，必须详细解释""",
        tools=crewai_tools,
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iterations=10,  # 解释任务通常不需要太多迭代
        max_execution_time=300,  # 5分钟超时
    )
    
    logger.info("IssueExplainerBot agent created successfully")
    return agent


# 缓存管理
_issue_explainer_agent: Optional[Agent] = None


async def get_issue_explainer_agent() -> Agent:
    """
    获取 IssueExplainerBot Agent 实例（使用缓存）
    
    Returns:
        IssueExplainerBot Agent 实例
    """
    global _issue_explainer_agent
    
    if _issue_explainer_agent is None:
        _issue_explainer_agent = await create_issue_explainer_agent()
    
    return _issue_explainer_agent


async def invalidate_issue_explainer_cache():
    """使 IssueExplainerBot 缓存失效"""
    global _issue_explainer_agent
    _issue_explainer_agent = None
    logger.info("IssueExplainerBot cache invalidated")

