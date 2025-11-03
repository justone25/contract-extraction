"""
语义检索模块
结合向量存储和文本向量化，实现语义检索功能
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional

from embeddings import EmbeddingClient, get_embedding_client
from vector_store import MilvusVectorStore, VectorSearchResult, get_vector_store

logger = logging.getLogger(__name__)


class SemanticRetriever:
    """语义检索器"""
    
    def __init__(
        self,
        embedding_client: EmbeddingClient = None,
        vector_store: MilvusVectorStore = None
    ):
        """
        初始化语义检索器
        
        参数:
        - embedding_client: 向量化客户端
        - vector_store: 向量存储
        """
        self.embedding_client = embedding_client or get_embedding_client()
        self.vector_store = vector_store or get_vector_store()
        
        logger.info("Initialized semantic retriever")
    
    async def index_document(
        self,
        document_id: str,
        sections: List[Dict[str, Any]]
    ) -> int:
        """
        索引文档章节
        
        参数:
        - document_id: 文档 ID
        - sections: 章节列表 [{"section_id": "", "content": "", "page_number": 1, "section_type": ""}]
        
        返回:
        - 索引的章节数
        """
        try:
            if not sections:
                logger.warning(f"No sections to index for document {document_id}")
                return 0
            
            logger.info(f"Indexing {len(sections)} sections for document {document_id}")
            
            # 提取文本内容
            texts = [section.get("content", "") for section in sections]
            
            # 生成向量
            embeddings = await self.embedding_client.embed_texts(texts)
            
            if len(embeddings) != len(sections):
                raise ValueError(f"Embeddings count ({len(embeddings)}) != sections count ({len(sections)})")
            
            # 插入向量存储
            count = self.vector_store.insert_sections(
                document_id=document_id,
                sections=sections,
                embeddings=embeddings
            )
            
            logger.info(f"Indexed {count} sections for document {document_id}")
            
            return count
            
        except Exception as e:
            logger.error(f"Error indexing document {document_id}: {e}", exc_info=True)
            raise
    
    async def search_by_text(
        self,
        query_text: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        section_type: Optional[str] = None
    ) -> List[VectorSearchResult]:
        """
        根据文本查询相关章节
        
        参数:
        - query_text: 查询文本
        - top_k: 返回结果数量
        - document_id: 可选，限制在特定文档内检索
        - section_type: 可选，限制章节类型
        
        返回:
        - 检索结果列表
        """
        try:
            logger.info(f"Searching for: '{query_text[:50]}...' (top_k={top_k})")
            
            # 生成查询向量
            query_embedding = await self.embedding_client.embed_text(query_text)
            
            # 向量检索
            results = self.vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k,
                document_id=document_id,
                section_type=section_type
            )
            
            logger.info(f"Found {len(results)} results")
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching by text: {e}", exc_info=True)
            raise
    
    async def search_by_field_name(
        self,
        field_name: str,
        field_description: str,
        document_id: str,
        top_k: int = 3
    ) -> List[VectorSearchResult]:
        """
        根据字段名称和描述查找相关章节
        
        参数:
        - field_name: 字段名称
        - field_description: 字段描述
        - document_id: 文档 ID
        - top_k: 返回结果数量
        
        返回:
        - 检索结果列表
        """
        try:
            # 构造查询文本
            query_text = f"{field_name}: {field_description}"
            
            logger.info(f"Searching for field '{field_name}' in document {document_id}")
            
            # 执行检索
            results = await self.search_by_text(
                query_text=query_text,
                top_k=top_k,
                document_id=document_id
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching by field name: {e}", exc_info=True)
            raise
    
    async def find_similar_sections(
        self,
        reference_text: str,
        top_k: int = 5,
        document_id: Optional[str] = None
    ) -> List[VectorSearchResult]:
        """
        查找与参考文本相似的章节
        
        参数:
        - reference_text: 参考文本
        - top_k: 返回结果数量
        - document_id: 可选，限制在特定文档内检索
        
        返回:
        - 检索结果列表
        """
        try:
            logger.info(f"Finding similar sections to: '{reference_text[:50]}...'")
            
            results = await self.search_by_text(
                query_text=reference_text,
                top_k=top_k,
                document_id=document_id
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error finding similar sections: {e}", exc_info=True)
            raise
    
    def delete_document(self, document_id: str) -> int:
        """
        删除文档索引
        
        参数:
        - document_id: 文档 ID
        
        返回:
        - 删除的记录数
        """
        try:
            count = self.vector_store.delete_document(document_id)
            logger.info(f"Deleted {count} sections for document {document_id}")
            return count
            
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {e}", exc_info=True)
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        try:
            return self.vector_store.get_collection_stats()
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}
    
    async def close(self):
        """关闭资源"""
        try:
            await self.embedding_client.close()
            self.vector_store.disconnect()
            logger.info("Closed semantic retriever")
        except Exception as e:
            logger.error(f"Error closing semantic retriever: {e}")


# 全局语义检索器实例
_semantic_retriever: Optional[SemanticRetriever] = None


def get_semantic_retriever() -> SemanticRetriever:
    """获取全局语义检索器实例"""
    global _semantic_retriever
    if _semantic_retriever is None:
        _semantic_retriever = SemanticRetriever()
    return _semantic_retriever
