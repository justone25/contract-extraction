"""
向量存储模块
使用 Milvus 实现文档向量化和语义检索
"""
import logging
import os
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import hashlib

from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility
)

logger = logging.getLogger(__name__)


@dataclass
class VectorSearchResult:
    """向量检索结果"""
    section_id: str  # 章节 ID
    document_id: str  # 文档 ID
    content: str  # 章节内容
    score: float  # 相似度分数
    page_number: int  # 页码
    section_type: str  # 章节类型
    metadata: Dict[str, Any] = None  # 额外元数据


class MilvusVectorStore:
    """Milvus 向量存储"""
    
    def __init__(
        self,
        host: str = None,
        port: int = None,
        collection_name: str = None,
        embedding_dim: int = 1024
    ):
        """
        初始化向量存储
        
        参数:
        - host: Milvus 主机地址
        - port: Milvus 端口
        - collection_name: 集合名称
        - embedding_dim: 向量维度
        """
        self.host = host or os.getenv("MILVUS_HOST", "localhost")
        self.port = int(port or os.getenv("MILVUS_PORT", "19530"))
        self.collection_name = collection_name or os.getenv("MILVUS_COLLECTION", "contract_sections")
        self.embedding_dim = embedding_dim
        
        self.collection: Optional[Collection] = None
        self._connected = False
        
        logger.info(f"Initialized Milvus vector store: {self.host}:{self.port}, collection: {self.collection_name}")
    
    def connect(self):
        """连接到 Milvus"""
        try:
            if self._connected:
                logger.debug("Already connected to Milvus")
                return
            
            connections.connect(
                alias="default",
                host=self.host,
                port=self.port
            )
            
            self._connected = True
            logger.info(f"Connected to Milvus at {self.host}:{self.port}")
            
            # 创建或加载集合
            self._ensure_collection()
            
        except Exception as e:
            logger.error(f"Failed to connect to Milvus: {e}", exc_info=True)
            raise
    
    def disconnect(self):
        """断开连接"""
        try:
            if self._connected:
                connections.disconnect(alias="default")
                self._connected = False
                logger.info("Disconnected from Milvus")
        except Exception as e:
            logger.error(f"Error disconnecting from Milvus: {e}")
    
    def _ensure_collection(self):
        """确保集合存在，不存在则创建"""
        try:
            # 检查集合是否存在
            if utility.has_collection(self.collection_name):
                logger.info(f"Collection '{self.collection_name}' already exists")
                self.collection = Collection(self.collection_name)
                self.collection.load()
                logger.info(f"Loaded collection '{self.collection_name}'")
            else:
                logger.info(f"Creating collection '{self.collection_name}'")
                self._create_collection()
                
        except Exception as e:
            logger.error(f"Error ensuring collection: {e}", exc_info=True)
            raise
    
    def _create_collection(self):
        """创建集合"""
        try:
            # 定义字段
            fields = [
                FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=64),
                FieldSchema(name="document_id", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="section_id", dtype=DataType.VARCHAR, max_length=64),
                FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=4000),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.embedding_dim),
                FieldSchema(name="page_number", dtype=DataType.INT64),
                FieldSchema(name="section_type", dtype=DataType.VARCHAR, max_length=50)
            ]
            
            # 创建 Schema
            schema = CollectionSchema(
                fields=fields,
                description="Contract sections with embeddings"
            )
            
            # 创建集合
            self.collection = Collection(
                name=self.collection_name,
                schema=schema
            )
            
            logger.info(f"Created collection '{self.collection_name}'")
            
            # 创建索引
            self._create_index()
            
            # 加载集合
            self.collection.load()
            logger.info(f"Loaded collection '{self.collection_name}'")
            
        except Exception as e:
            logger.error(f"Error creating collection: {e}", exc_info=True)
            raise
    
    def _create_index(self):
        """创建向量索引"""
        try:
            index_params = {
                "metric_type": "COSINE",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128}
            }
            
            self.collection.create_index(
                field_name="embedding",
                index_params=index_params
            )
            
            logger.info(f"Created index on 'embedding' field")
            
        except Exception as e:
            logger.error(f"Error creating index: {e}", exc_info=True)
            raise
    
    def insert_sections(
        self,
        document_id: str,
        sections: List[Dict[str, Any]],
        embeddings: List[List[float]]
    ) -> int:
        """
        插入文档章节
        
        参数:
        - document_id: 文档 ID
        - sections: 章节列表 [{"section_id": "", "content": "", "page_number": 1, "section_type": ""}]
        - embeddings: 向量列表
        
        返回:
        - 插入的记录数
        """
        try:
            if not self._connected:
                self.connect()
            
            if len(sections) != len(embeddings):
                raise ValueError(f"Sections count ({len(sections)}) != embeddings count ({len(embeddings)})")
            
            # 准备数据
            ids = []
            document_ids = []
            section_ids = []
            contents = []
            page_numbers = []
            section_types = []
            
            for section, embedding in zip(sections, embeddings):
                # 生成唯一 ID
                section_id = section.get("section_id", "")
                unique_id = self._generate_id(document_id, section_id)
                
                ids.append(unique_id)
                document_ids.append(document_id)
                section_ids.append(section_id)
                contents.append(section.get("content", "")[:4000])  # 限制长度
                page_numbers.append(section.get("page_number", 0))
                section_types.append(section.get("section_type", "unknown"))
            
            # 插入数据
            entities = [
                ids,
                document_ids,
                section_ids,
                contents,
                embeddings,
                page_numbers,
                section_types
            ]
            
            insert_result = self.collection.insert(entities)
            self.collection.flush()
            
            logger.info(f"Inserted {len(sections)} sections for document {document_id}")
            
            return len(sections)
            
        except Exception as e:
            logger.error(f"Error inserting sections: {e}", exc_info=True)
            raise
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_id: Optional[str] = None,
        section_type: Optional[str] = None
    ) -> List[VectorSearchResult]:
        """
        向量检索
        
        参数:
        - query_embedding: 查询向量
        - top_k: 返回结果数量
        - document_id: 可选，限制在特定文档内检索
        - section_type: 可选，限制章节类型
        
        返回:
        - 检索结果列表
        """
        try:
            if not self._connected:
                self.connect()
            
            # 构建过滤表达式
            filter_expr = []
            if document_id:
                filter_expr.append(f'document_id == "{document_id}"')
            if section_type:
                filter_expr.append(f'section_type == "{section_type}"')
            
            expr = " && ".join(filter_expr) if filter_expr else None
            
            # 搜索参数
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }
            
            # 执行搜索
            results = self.collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=expr,
                output_fields=["document_id", "section_id", "content", "page_number", "section_type"]
            )
            
            # 解析结果
            search_results = []
            for hits in results:
                for hit in hits:
                    search_results.append(VectorSearchResult(
                        section_id=hit.entity.get("section_id"),
                        document_id=hit.entity.get("document_id"),
                        content=hit.entity.get("content"),
                        score=hit.score,
                        page_number=hit.entity.get("page_number"),
                        section_type=hit.entity.get("section_type")
                    ))
            
            logger.info(f"Found {len(search_results)} results for query")
            
            return search_results
            
        except Exception as e:
            logger.error(f"Error searching: {e}", exc_info=True)
            raise
    
    def delete_document(self, document_id: str) -> int:
        """
        删除文档的所有章节
        
        参数:
        - document_id: 文档 ID
        
        返回:
        - 删除的记录数
        """
        try:
            if not self._connected:
                self.connect()
            
            expr = f'document_id == "{document_id}"'
            result = self.collection.delete(expr)
            self.collection.flush()
            
            logger.info(f"Deleted sections for document {document_id}")
            
            return result.delete_count
            
        except Exception as e:
            logger.error(f"Error deleting document: {e}", exc_info=True)
            raise
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        try:
            if not self._connected:
                self.connect()
            
            stats = self.collection.num_entities
            
            return {
                "collection_name": self.collection_name,
                "total_entities": stats,
                "embedding_dim": self.embedding_dim
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}", exc_info=True)
            return {}
    
    def _generate_id(self, document_id: str, section_id: str) -> str:
        """生成唯一 ID"""
        combined = f"{document_id}_{section_id}"
        return hashlib.md5(combined.encode()).hexdigest()[:64]


# 全局向量存储实例
_vector_store: Optional[MilvusVectorStore] = None


def get_vector_store() -> MilvusVectorStore:
    """获取全局向量存储实例"""
    global _vector_store
    if _vector_store is None:
        _vector_store = MilvusVectorStore()
        _vector_store.connect()
    return _vector_store
