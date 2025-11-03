"""
规则引擎 API 客户端
通过 HTTP 调用 rule-engine 服务获取规则执行结果
"""
import httpx
import logging
from typing import Dict, Any, Optional
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from common.config import settings

logger = logging.getLogger(__name__)


class RuleEngineClient:
    """规则引擎 API 客户端"""
    
    def __init__(self):
        # rule-engine 服务的 URL（从配置或环境变量获取）
        self.base_url = os.getenv("RULE_ENGINE_URL", f"http://localhost:8082/api/rule-engine")
        self.timeout = 30.0
    
    async def get_execution_summary(self, batch_id: str) -> Dict[str, Any]:
        """
        根据批次ID获取执行结果汇总
        
        参数:
        - batch_id: 批次ID
        
        返回:
        - 规则执行结果汇总
        """
        try:
            url = f"{self.base_url}/execution/summary/{batch_id}"
            logger.info(f"Fetching execution summary from: {url}")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Error fetching execution summary: {e}")
            raise Exception(f"Failed to fetch execution summary: {str(e)}")
    
    async def get_execution_history(self, business_id: str) -> list[Dict[str, Any]]:
        """
        根据业务ID获取执行历史
        
        参数:
        - business_id: 业务编号
        
        返回:
        - 执行历史列表（最新在前）
        """
        try:
            url = f"{self.base_url}/execution/history/{business_id}"
            logger.info(f"Fetching execution history from: {url}")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                history = response.json()
                # 如果返回的是列表，返回第一个（最新的）
                if isinstance(history, list) and len(history) > 0:
                    return history[0]
                return history
        except httpx.HTTPError as e:
            logger.error(f"Error fetching execution history: {e}")
            raise Exception(f"Failed to fetch execution history: {str(e)}")
    
    async def get_latest_execution(self, business_id: str, batch_id: Optional[str] = None) -> Dict[str, Any]:
        """
        获取最新的执行结果（优先使用 batch_id，否则使用 business_id）
        
        参数:
        - business_id: 业务编号
        - batch_id: 批次ID（可选）
        
        返回:
        - 规则执行结果汇总
        """
        if batch_id:
            return await self.get_execution_summary(batch_id)
        else:
            result = await self.get_execution_history(business_id)
            # 如果返回的是字典，直接返回；如果是列表，返回第一个
            if isinstance(result, dict):
                return result
            elif isinstance(result, list) and len(result) > 0:
                return result[0]
            else:
                raise Exception(f"No execution found for business_id: {business_id}")








