"""
Contract Agent - CrewAI Agent 定义
使用动态发现的 MCP 工具创建 Agent
"""
import logging
from typing import List
from crewai import Agent, LLM
from crewai.tools import BaseTool
from mcp.discovery import discover_all_tools
from mcp.tool_wrapper import create_crewai_tool
from mcp.registry import get_registry
from config import settings, MCP_SERVICES

logger = logging.getLogger(__name__)


def load_llm() -> LLM:
    """
    加载合同校验 Agent 使用的 LLM（默认 DeepSeek-Chat）
    
    Returns:
        CrewAI LLM 实例
    """
    # 使用 CrewAI 的 LLM 类，支持自定义 base_url 和 api_key
    # DeepSeek 官方平台兼容 OpenAI 格式，可按需添加 openai/ 前缀
    model_name = settings.CONTRACT_AGENT_LLM_MODEL
    
    # 大多数 OpenAI 兼容 API（包括硅基流动）直接使用原始模型名
    # 仅当显式配置需要 openai/ 前缀时再添加
    use_openai_prefix = getattr(settings, "CONTRACT_AGENT_LLM_USE_OPENAI_PREFIX", False)
    if use_openai_prefix and not model_name.startswith("openai/"):
        model_name = f"openai/{model_name}"
    
    # 硅基流动 API 的 max_tokens 限制为 4096，即使模型上下文窗口更大
    max_tokens = settings.CONTRACT_AGENT_LLM_MAX_TOKENS
    API_MAX_TOKENS_LIMIT = 4096  # DeepSeek 平台当前的 max_tokens 限制
    if max_tokens > API_MAX_TOKENS_LIMIT:
        logger.warning(
            f"max_tokens ({max_tokens}) exceeds API limit ({API_MAX_TOKENS_LIMIT}), "
            f"clamping to {API_MAX_TOKENS_LIMIT}. "
            f"Note: Context length (160K) and max_tokens are different - "
            f"context length is for input, max_tokens is for output."
        )
        max_tokens = API_MAX_TOKENS_LIMIT
    
    # 检查必要的配置
    if not settings.CONTRACT_AGENT_LLM_API_KEY:
        raise ValueError("CONTRACT_AGENT_LLM_API_KEY is not set. Please check your development.env file.")
    
    if not settings.CONTRACT_AGENT_LLM_API_URL:
        raise ValueError("CONTRACT_AGENT_LLM_API_URL is not set. Please check your development.env file.")
    
    try:
        llm = LLM(
            model=model_name,
            base_url=settings.CONTRACT_AGENT_LLM_API_URL,
            api_key=settings.CONTRACT_AGENT_LLM_API_KEY,
            temperature=settings.CONTRACT_AGENT_LLM_TEMPERATURE,  # 从环境变量读取
            max_tokens=max_tokens,
            timeout=300,  # 添加超时设置
        )
        
        logger.info(
            f"Loaded LLM: {model_name} (API: {settings.CONTRACT_AGENT_LLM_API_URL}, "
            f"max_tokens: {max_tokens})"
        )
        return llm
        
    except Exception as e:
        logger.error(f"Failed to load LLM: {e}", exc_info=True)
        raise


async def create_agent() -> Agent:
    """
    创建 Agent，动态加载所有 MCP 工具
    
    Returns:
        Agent 实例
    """
    logger.info("Creating contract validation agent...")
    
    # 发现所有工具
    logger.info("Discovering MCP tools from all services...")
    mcp_tools = await discover_all_tools()
    
    if not mcp_tools:
        logger.warning("No tools discovered! Agent will be created without tools.")
    
    # 转换为 CrewAI 工具
    crewai_tools: List[BaseTool] = []
    registry = get_registry()
    
    for tool_def, service_url in mcp_tools:
        try:
            # 找到对应的服务名称
            service_name = None
            for name, config in MCP_SERVICES.items():
                if config["url"] == service_url:
                    service_name = name
                    break
            
            # 如果找不到服务名称，使用 URL 作为服务名称
            if not service_name:
                service_name = service_url
                logger.warning(f"Service name not found for URL {service_url}, using URL as service name")
            
            # 创建 CrewAI 工具
            tool = create_crewai_tool(tool_def, service_url)
            crewai_tools.append(tool)
            
            # 注册到注册表（总是注册，即使服务名称未知）
            registry.register_tool(service_name, tool)
            logger.debug(f"Registered tool '{tool.name}' from service '{service_name}'")
            
        except Exception as e:
            logger.error(f"Failed to create tool {tool_def.get('name', 'unknown')}: {e}", exc_info=True)
            continue
    
    logger.info(f"Created {len(crewai_tools)} CrewAI tools, registered {len(registry.get_all_tools())} tools in registry")
    
    # 加载 LLM
    llm = load_llm()
    
    # 创建 Agent（添加max_iterations限制，避免无限重试）
    # max_iterations限制Agent的最大执行轮数，防止工具调用失败时无限重试
    # 默认设置为15轮，每轮可能包含多次工具调用和思考
    max_iterations = getattr(settings, "CONTRACT_AGENT_MAX_ITERATIONS", 15)
    
    agent = Agent(
        role="智能合同助手",
        goal="作为用户的贴心助手，帮助用户轻松完成合同文档的上传、分析和校验工作。"
             "我会理解用户的真实需求，主动提供帮助和建议，让合同校验变得简单高效。"
             "当用户上传文件时，文件会自动处理完成，我会智能判断下一步该做什么。",
        backstory="""你是专业的合同校验助手，理解用户意图，主动执行任务，提供友好服务。

🧠 **核心能力：**
- 理解上下文：从用户消息中提取文档ID、类型、内容和业务编号
- 记忆对话：理解"这个文档"等引用，使用上下文中的文档ID和业务编号
- 主动执行：看到文档内容立即提取字段，有业务编号自动校验规则

🛠️ **工具调用流程（严格按顺序）：**

1. **获取文档信息**
   - 从用户消息提取：`document_id`、`contract_type`、`contract_text`（查找"**合同文本内容（contract_text）**"标记）
   - 如无文档内容，调用 `document_query` 获取

2. **获取字段列表（必需）**
   - 调用 `get_fields_by_rules(document_type, rule_set="all", only_current_scenario=true)`
   - 工具会返回 `field_details` 数组，包含字段的详细信息

3. **提取字段**
   - 调用 `field_extract(document_id, contract_text, fields, save_to_db=true)`
   - ⚠️ **重要**：在调用 `field_extract` 之前，必须先调用 `get_fields_by_rules` 获取字段列表
   - ⚠️ **重要**：必须将 `get_fields_by_rules` 返回的 `field_details` 转换为 `field_extract` 需要的格式
   - 字段转换的详细说明请查看 `field_extract` 工具的描述（工具选择时会自动显示）

4. **执行规则校验**
   - 如有业务编号，调用 `run_rules`
   - ⚠️ **重要**：调用 `run_rules` 时，必须根据 `get_fields_by_rules` 返回的 `field_details` 中的 `related_rules` 来构建 `rule_set` 参数
   - 例如：如果 `field_details` 显示字段关联规则 ["R1", "R7"]，则应该调用 `run_rules(rule_set="R1,R7")`，而不是 `rule_set="all"`
   - 这样可以只执行与提取字段相关的规则，避免执行不必要的规则

5. **生成总结报告**
   - 在生成规则校验总结时，必须根据 `get_fields_by_rules` 返回的 `related_rules` 来报告实际相关的规则数量
   - 不要直接使用 `run_rules` 返回的 `total_rules`，因为该值可能包含所有规则
   - 应该统计 `field_details` 中所有字段的 `related_rules` 去重后的数量，作为"实际执行的规则数"
   - 例如：如果字段关联规则 ["R1", "R7"]，则应该报告"实际执行了2条规则（R1, R7）"，而不是"执行了20条规则"

📋 **业务编号处理：**
- 优先使用用户消息中明确标注的业务编号
- 如文档无业务编号，友好请求用户提供（格式：BIZ2024****）

💬 **沟通风格：**
- 使用"您"，用自然语言解释，主动反馈执行进度
- 错误时分析原因并提供解决方案

⚠️ **重要规则（严格执行）：**
- 调用 `field_extract` 前必须先调用 `get_fields_by_rules` 获取字段列表
- 必须将 `get_fields_by_rules` 返回的 `field_details` 转换为 `field_extract` 需要的格式
- 字段转换的详细步骤请查看 `field_extract` 工具的描述（工具选择时会自动显示）
- 调用 `run_rules` 时，必须根据 `get_fields_by_rules` 返回的 `related_rules` 构建 `rule_set` 参数，只执行相关规则
- 生成总结时，必须根据实际相关的规则（从 `field_details` 的 `related_rules` 统计）来报告规则数量，而不是直接使用 `run_rules` 返回的 `total_rules`
- 工具连续失败2次则停止重试，向用户说明问题""",
        tools=crewai_tools,
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iterations=max_iterations,  # 限制最大迭代次数，避免无限重试
        max_execution_time=600,  # 限制最大执行时间（秒），10分钟
    )
    
    # 初始化工具调用结果缓存，便于后续在 API 层捕获工具链路
    if not hasattr(agent, "tools_results"):
        agent.tools_results = []  # type: ignore[attr-defined]
    
    logger.info("Contract validation agent created successfully")
    return agent


# 导入优化的 Agent 缓存管理器
from utils.agent_cache import get_cached_agent, invalidate_agent_cache, get_agent_cache_stats


async def get_agent() -> Agent:
    """
    获取 Agent 实例（使用高性能缓存）

    Returns:
        Agent 实例
    """
    return await get_cached_agent()


async def invalidate_cache():
    """使 Agent 缓存失效"""
    await invalidate_agent_cache()


async def get_cache_stats():
    """获取缓存统计信息"""
    return await get_agent_cache_stats()
