"""
文本向量化模块
使用硅基流动的 embedding 模型生成文本向量
"""
import logging
import os
from typing import List, Optional
import httpx

logger = logging.getLogger(__name__)


class EmbeddingClient:
    """文本向量化客户端"""
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = "https://api.siliconflow.cn/v1",
        model: str = "BAAI/bge-large-zh-v1.5",
        timeout: int = 60
    ):
        """
        初始化向量化客户端
        
        参数:
        - api_key: API 密钥
        - base_url: API 基础 URL
        - model: 模型名称
        - timeout: 超时时间（秒）
        """
        self.api_key = api_key or os.getenv("DEEPSEEK_OCR_API_KEY")
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        
        if not self.api_key:
            raise ValueError("API key is required")
        
        # 设置请求头
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        self.client = httpx.AsyncClient(timeout=timeout, headers=headers)
        
        logger.info(f"Initialized embedding client: {base_url} (model: {model})")
    
    async def embed_text(self, text: str) -> List[float]:
        """
        对单个文本生成向量
        
        参数:
        - text: 输入文本
        
        返回:
        - 向量（浮点数列表）
        """
        try:
            results = await self.embed_texts([text])
            return results[0] if results else []
            
        except Exception as e:
            logger.error(f"Error embedding text: {e}", exc_info=True)
            raise
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        对多个文本批量生成向量
        
        参数:
        - texts: 文本列表
        
        返回:
        - 向量列表
        """
        try:
            if not texts:
                return []
            
            # 准备请求
            request_data = {
                "model": self.model,
                "input": texts,
                "encoding_format": "float"
            }
            
            logger.debug(f"Embedding {len(texts)} texts")
            
            # 调用 API
            response = await self.client.post(
                f"{self.base_url}/embeddings",
                json=request_data
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # 解析响应
                if "data" in result:
                    embeddings = []
                    for item in sorted(result["data"], key=lambda x: x["index"]):
                        embeddings.append(item["embedding"])
                    
                    logger.debug(f"Generated {len(embeddings)} embeddings")
                    return embeddings
                else:
                    logger.error(f"Invalid response format: {result}")
                    return []
            else:
                error_msg = f"API request failed: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"Error embedding texts: {e}", exc_info=True)
            raise
    
    async def close(self):
        """关闭客户端"""
        await self.client.aclose()


# 全局 embedding 客户端实例
_embedding_client: Optional[EmbeddingClient] = None


def get_embedding_client() -> EmbeddingClient:
    """获取全局 embedding 客户端实例"""
    global _embedding_client
    if _embedding_client is None:
        _embedding_client = EmbeddingClient()
    return _embedding_client
