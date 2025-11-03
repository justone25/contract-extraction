"""
字段提取结果持久化模块
将提取结果保存到数据库
"""
import logging
import sys
import os
from typing import List, Optional
from datetime import datetime

# 添加 common 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../common'))

from database import SessionLocal, ExtractedField, ContractDocument
from field_extraction_service import FieldExtractionResult

logger = logging.getLogger(__name__)


class FieldPersistenceService:
    """字段持久化服务"""
    
    def __init__(self):
        """初始化持久化服务"""
        logger.info("Initialized FieldPersistenceService")
    
    def save_extraction_result(
        self,
        document_id: str,
        result: FieldExtractionResult
    ) -> Optional[int]:
        """
        保存单个字段提取结果
        
        参数:
        - document_id: 文档 ID
        - result: 提取结果
        
        返回:
        - 记录 ID，失败返回 None
        """
        if not result.success or result.needs_confirmation:
            logger.info(
                "Skip persisting field %s for document %s (success=%s, needs_confirmation=%s)",
                result.field_name,
                document_id,
                result.success,
                result.needs_confirmation,
            )
            return None
        
        db = SessionLocal()
        try:
            # 检查文档是否存在
            document = db.query(ContractDocument).filter(
                ContractDocument.id == document_id
            ).first()
            
            if not document:
                logger.warning(f"Document {document_id} not found")
                return None
            
            # 创建提取字段记录
            extracted_field = ExtractedField(
                document_id=document_id,
                field_name=result.field_name,
                raw_text=result.raw_text,
                standardized_value=result.standardized_value,
                confidence=float(result.confidence) if result.confidence else None,
                source_location=result.source_location,
                needs_confirmation=result.needs_confirmation,
                extraction_method=result.extraction_method.value if result.extraction_method else None,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            db.add(extracted_field)
            db.commit()
            db.refresh(extracted_field)
            
            logger.info(f"Saved extraction result for field {result.field_name}, ID: {extracted_field.id}")
            
            return extracted_field.id
            
        except Exception as e:
            logger.error(f"Error saving extraction result: {e}", exc_info=True)
            db.rollback()
            return None
        finally:
            db.close()
    
    def save_extraction_results(
        self,
        document_id: str,
        results: List[FieldExtractionResult]
    ) -> List[int]:
        """
        批量保存字段提取结果
        
        参数:
        - document_id: 文档 ID
        - results: 提取结果列表
        
        返回:
        - 记录 ID 列表
        """
        valid_results = [
            r for r in results
            if r.success and not r.needs_confirmation
        ]
        
        if not valid_results:
            logger.info(
                "No high-confidence extraction results to persist for document %s",
                document_id
            )
            return []
        
        db = SessionLocal()
        try:
            # 检查文档是否存在
            document = db.query(ContractDocument).filter(
                ContractDocument.id == document_id
            ).first()
            
            if not document:
                logger.warning(f"Document {document_id} not found")
                return []
            
            # 批量创建记录
            extracted_fields = []
            for result in valid_results:
                extracted_field = ExtractedField(
                    document_id=document_id,
                    field_name=result.field_name,
                    raw_text=result.raw_text,
                    standardized_value=result.standardized_value,
                    confidence=float(result.confidence) if result.confidence else None,
                    source_location=result.source_location,
                    needs_confirmation=result.needs_confirmation,
                    extraction_method=result.extraction_method.value if result.extraction_method else None,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                extracted_fields.append(extracted_field)
            
            db.bulk_save_objects(extracted_fields, return_defaults=True)
            db.commit()
            
            # 获取 ID 列表
            ids = [field.id for field in extracted_fields]
            
            logger.info(f"Saved {len(ids)} extraction results for document {document_id}")
            
            return ids
            
        except Exception as e:
            logger.error(f"Error saving extraction results: {e}", exc_info=True)
            db.rollback()
            return []
        finally:
            db.close()
    
    def get_extraction_results(
        self,
        document_id: str,
        field_name: Optional[str] = None
    ) -> List[ExtractedField]:
        """
        获取文档的提取结果
        
        参数:
        - document_id: 文档 ID
        - field_name: 可选，字段名称过滤
        
        返回:
        - 提取字段列表
        """
        db = SessionLocal()
        try:
            query = db.query(ExtractedField).filter(
                ExtractedField.document_id == document_id
            )
            
            if field_name:
                query = query.filter(ExtractedField.field_name == field_name)
            
            results = query.all()
            
            logger.info(f"Retrieved {len(results)} extraction results for document {document_id}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving extraction results: {e}", exc_info=True)
            return []
        finally:
            db.close()
    
    def update_field_confirmation(
        self,
        field_id: int,
        confirmed_value: any,
        confirmed_by: str
    ) -> bool:
        """
        更新字段确认信息
        
        参数:
        - field_id: 字段 ID
        - confirmed_value: 确认后的值
        - confirmed_by: 确认人
        
        返回:
        - 是否成功
        """
        db = SessionLocal()
        try:
            field = db.query(ExtractedField).filter(
                ExtractedField.id == field_id
            ).first()
            
            if not field:
                logger.warning(f"Field {field_id} not found")
                return False
            
            # 更新确认信息
            field.standardized_value = confirmed_value
            field.needs_confirmation = False
            field.confirmed_by = confirmed_by
            field.confirmed_at = datetime.utcnow()
            field.updated_at = datetime.utcnow()
            
            db.commit()
            
            logger.info(f"Updated field {field_id} confirmation by {confirmed_by}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating field confirmation: {e}", exc_info=True)
            db.rollback()
            return False
        finally:
            db.close()
    
    def get_fields_needing_confirmation(
        self,
        document_id: Optional[str] = None
    ) -> List[ExtractedField]:
        """
        获取需要人工确认的字段
        
        参数:
        - document_id: 可选，文档 ID 过滤
        
        返回:
        - 需要确认的字段列表
        """
        db = SessionLocal()
        try:
            query = db.query(ExtractedField).filter(
                ExtractedField.needs_confirmation == True
            )
            
            if document_id:
                query = query.filter(ExtractedField.document_id == document_id)
            
            results = query.all()
            
            logger.info(f"Found {len(results)} fields needing confirmation")
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving fields needing confirmation: {e}", exc_info=True)
            return []
        finally:
            db.close()
    
    def delete_extraction_results(
        self,
        document_id: str
    ) -> int:
        """
        删除文档的所有提取结果
        
        参数:
        - document_id: 文档 ID
        
        返回:
        - 删除的记录数
        """
        db = SessionLocal()
        try:
            count = db.query(ExtractedField).filter(
                ExtractedField.document_id == document_id
            ).delete()
            
            db.commit()
            
            logger.info(f"Deleted {count} extraction results for document {document_id}")
            
            return count
            
        except Exception as e:
            logger.error(f"Error deleting extraction results: {e}", exc_info=True)
            db.rollback()
            return 0
        finally:
            db.close()


# 全局持久化服务实例
_persistence_service: Optional[FieldPersistenceService] = None


def get_field_persistence_service() -> FieldPersistenceService:
    """获取全局持久化服务实例"""
    global _persistence_service
    if _persistence_service is None:
        _persistence_service = FieldPersistenceService()
    return _persistence_service
