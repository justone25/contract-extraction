"""
MCP 工具自动发现
扫描配置的服务端点，自动发现所有可用工具
"""
import logging
from typing import List, Tuple, Dict, Any
from mcp.client import MCPClient, MCPError
from config import MCP_SERVICES

logger = logging.getLogger(__name__)


async def discover_service_tools(service_url: str) -> List[Dict[str, Any]]:
    """
    发现单个服务的工具
    
    Args:
        service_url: MCP 服务 URL
    
    Returns:
        工具列表
    """
    client = MCPClient()
    try:
        # 尝试初始化连接（可选）
        try:
            await client.initialize(service_url)
            logger.debug(f"Successfully initialized connection to {service_url}")
        except Exception as e:
            logger.debug(f"Initialize skipped for {service_url}: {e}")
        
        # 获取工具列表
        logger.info(f"Attempting to list tools from {service_url}")
        tools = await client.list_tools(service_url)
        logger.info(f"Discovered {len(tools)} tools from {service_url}")
        if tools:
            for tool in tools:
                logger.debug(f"  - Tool: {tool.get('name', 'unknown')}")
        return tools
    except MCPError as e:
        logger.error(f"Failed to discover tools from {service_url}: MCPError - {e.message} (code: {e.code})")
        return []
    except Exception as e:
        logger.error(f"Unexpected error discovering tools from {service_url}: {type(e).__name__}: {e}", exc_info=True)
        return []
    finally:
        await client.close()


async def discover_all_tools() -> List[Tuple[Dict[str, Any], str]]:
    """
    发现所有服务的工具
    
    注意：document_ingest 工具会被过滤掉，因为文档上传应该由前端直接调用 REST API，
    而不是通过 Agent。Agent 只处理已上传文档的查询和分析。
    
    Returns:
        工具列表，每个元素为 (工具定义, 服务URL) 的元组
    """
    # 需要排除的工具列表（这些工具应该由前端直接调用 REST API）
    EXCLUDED_TOOLS = {
        "document_ingest",  # 文档上传应该由前端直接调用 REST API
    }
    
    all_tools = []
    
    for service_name, service_config in MCP_SERVICES.items():
        service_url = service_config["url"]
        logger.info(f"Discovering tools from {service_name} at {service_url}")
        
        try:
            tools = await discover_service_tools(service_url)
            for tool in tools:
                tool_name = tool.get('name', 'unknown')
                
                # 过滤掉排除的工具
                if tool_name in EXCLUDED_TOOLS:
                    logger.info(f"Excluding tool '{tool_name}' (should be called directly via REST API)")
                    continue
                
                all_tools.append((tool, service_url))
                logger.debug(f"Discovered tool: {tool_name} from {service_name}")
        except Exception as e:
            logger.error(f"Failed to discover tools from {service_name}: {e}")
            continue
    
    logger.info(f"Total discovered {len(all_tools)} tools from {len(MCP_SERVICES)} services (after filtering)")
    return all_tools

