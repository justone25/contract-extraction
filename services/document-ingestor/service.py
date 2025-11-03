"""
文档入库服务
"""
import sys
import os
import logging
from fastapi import UploadFile
from sqlalchemy.orm import Session
from datetime import datetime
from io import BytesIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from common.database import ContractDocument, AuditTrail
from common.config import settings

from storage import MinIOStorage
from utils import (
    generate_document_id,
    calculate_file_hash,
    is_supported_file_type,
    get_content_type,
    generate_object_name,
    get_file_extension
)
from models import DocumentUploadResponse, DocumentInfo
from ocr_service import OCRService
from layout_parser import LayoutParser

logger = logging.getLogger(__name__)


class DocumentIngestorService:
    """文档入库服务"""
    
    def __init__(self, storage: MinIOStorage):
        self.storage = storage
        self.ocr_service = OCRService()
        self.layout_parser = LayoutParser()
    
    async def upload_document(
        self,
        file: UploadFile,
        business_id: str,
        contract_type: str = None,
        upload_user: str = None,
        db: Session = None
    ) -> DocumentUploadResponse:
        """
        上传文档
        
        参数:
        - file: 上传的文件
        - business_id: 业务编号
        - contract_type: 合同类型（可选）
        - upload_user: 上传用户
        - db: 数据库会话
        
        返回:
        - 文档上传响应
        """
        try:
            # 1. 验证文件类型
            if not is_supported_file_type(file.filename):
                raise ValueError(f"不支持的文件类型: {file.filename}")
            
            # 2. 读取文件内容
            file_content = await file.read()
            file_size = len(file_content)
            
            # 记录接收到的文件信息
            logger.info(f"[文件接收] 接收到文件: {file.filename}, 大小: {file_size} bytes")
            if file_size > 0:
                # 记录文件头信息（用于调试）
                file_header_20 = file_content[:20].hex()
                file_header_50 = file_content[:50].hex()
                logger.info(f"[文件接收] 文件头 (前20字节): {file_header_20}")
                logger.info(f"[文件接收] 文件头 (前50字节): {file_header_50}")
                
                # 检查是否是有效的图片文件头
                if file_content[:2] == b'\xff\xd8':
                    logger.info(f"[文件接收] ✓ 检测到有效的 JPEG 文件头 (FF D8)")
                elif file_content[:8] == b'\x89PNG\r\n\x1a\n':
                    logger.info(f"[文件接收] ✓ 检测到有效的 PNG 文件头")
                else:
                    logger.warning(f"[文件接收] ⚠️ 文件头不符合常见图片格式，前2字节: {file_content[:2].hex()}")
            else:
                logger.error(f"[文件接收] 错误: 文件内容为空!")
                raise ValueError("上传的文件内容为空")
            
            # 3. 计算文件哈希（使用独立的 BytesIO 对象，避免影响后续上传）
            file_hash = calculate_file_hash(BytesIO(file_content))
            logger.info(f"[文件接收] File hash: {file_hash} (前16位: {file_hash[:16]}...)")
            
            # 4. 检查文件是否已存在（去重）
            # 如果business_id为空，只根据file_hash检查
            final_business_id = business_id if business_id and business_id.strip() else ''
            if final_business_id:
                existing_doc = db.query(ContractDocument).filter(
                    ContractDocument.file_hash == file_hash,
                    ContractDocument.business_id == final_business_id
                ).first()
            else:
                # business_id为空时，只根据file_hash检查（允许重复上传，因为business_id待定）
                existing_doc = None
            
            if existing_doc:
                logger.info(f"Document already exists: {existing_doc.id}")
                return DocumentUploadResponse(
                    document_id=existing_doc.id,
                    business_id=existing_doc.business_id,
                    contract_type=existing_doc.contract_type,
                    file_path=existing_doc.file_path,
                    file_hash=existing_doc.file_hash,
                    file_size=file_size,
                    status=existing_doc.status,
                    upload_time=existing_doc.upload_time,
                    content_text=existing_doc.content_text
                )
            
            # 5. 生成文档 ID
            document_id = generate_document_id()
            
            # 6. 生成存储路径（使用business_id或占位符）
            final_business_id = business_id if business_id and business_id.strip() else 'PENDING_BIZ'
            object_name = generate_object_name(final_business_id, document_id, file.filename)
            
            # 7. 上传到 MinIO（使用原始文件内容的独立副本，确保不会被其他操作修改）
            content_type = get_content_type(file.filename)
            # 创建一个新的 BytesIO 对象，确保上传的是原始文件内容
            upload_file_data = BytesIO(file_content)
            # metadata 中的非 ASCII 字符会在 storage.py 中自动编码
            file_path = self.storage.upload_file(
                file_data=upload_file_data,
                object_name=object_name,
                content_type=content_type,
                metadata={
                    'business_id': business_id,
                    'document_id': document_id,
                    'original_filename': file.filename  # storage.py 会自动处理非 ASCII 字符
                }
            )
            
            # 验证上传的文件完整性（可选，用于调试）
            try:
                downloaded_content = self.storage.download_file(object_name)
                downloaded_hash = calculate_file_hash(BytesIO(downloaded_content))
                if downloaded_hash != file_hash:
                    logger.error(
                        f"File integrity check failed! "
                        f"Original hash: {file_hash}, "
                        f"Downloaded hash: {downloaded_hash}"
                    )
                else:
                    logger.info(f"File integrity verified: hash matches ({file_hash[:16]}...)")
            except Exception as e:
                logger.warning(f"File integrity check skipped: {e}")
            
            # 8. 如果未指定合同类型，尝试自动识别
            if not contract_type:
                contract_type = self._detect_contract_type(file.filename)
            
            # 9. 执行 OCR 处理（异步，不阻塞上传）
            ocr_confidence = None
            ocr_text = None
            layout_info = None
            ocr_error_message = None  # OCR错误信息
            file_ext = None  # 文件扩展名（用于判断是否需要OCR）
            
            # 计算文件公网地址（必需，因为 DeepSeek OCR 只支持公网 URL）
            public_url = None
            if settings.MINIO_PUBLIC_ENDPOINT:
                public_base = settings.MINIO_PUBLIC_ENDPOINT.rstrip('/')
                object_path = f"{self.storage.bucket_name}/{object_name}".lstrip('/')
                public_url = f"{public_base}/{object_path}"
                logger.info(f"Generated public URL for OCR: {public_url}")
            else:
                logger.warning(
                    "MINIO_PUBLIC_ENDPOINT is not configured. "
                    "OCR processing will fail because DeepSeek OCR requires a publicly accessible image URL. "
                    "Please configure MINIO_PUBLIC_ENDPOINT (e.g., https://minio.ljy.life) in your environment."
                )

            try:
                file_ext = get_file_extension(file.filename)
                logger.info(f"Starting document processing for {document_id} ({file_ext})")
                
                # 对于图片文件，必须提供公网 URL
                if file_ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp']:
                    if not public_url:
                        error_msg = (
                            f"Cannot process image file {file.filename}: "
                            "MINIO_PUBLIC_ENDPOINT is not configured. "
                            "DeepSeek OCR service requires a publicly accessible image URL. "
                            "Please configure MINIO_PUBLIC_ENDPOINT (e.g., https://minio.ljy.life) "
                            "and ensure Cloudflare Tunnel is running."
                        )
                        logger.error(error_msg)
                        raise ValueError(error_msg)
                
                ocr_result = await self.ocr_service.process_document(
                    file_content,
                    file_type=file_ext,
                    contract_type=contract_type,
                    preprocess=True,
                    file_url=public_url,
                    filename=file.filename
                )
                ocr_confidence = ocr_result.get('confidence', 0.0)

                # 对于文档解析格式（DOCX、DOC等），优先使用转换的 Markdown 文本
                # 对于 OCR 格式（PDF、图片等），直接使用返回的文本（已经是 Markdown）
                if ocr_result.get('extraction_method', '').startswith('doc_markdown_'):
                    ocr_text = ocr_result.get('markdown_text') or ocr_result.get('text', '')
                else:
                    ocr_text = ocr_result.get('text', '')  # OCR 结果已经是 Markdown

                extraction_method = ocr_result.get('extraction_method', 'unknown')

                logger.info(f"Document processing completed with confidence: {ocr_confidence:.2f}, method: {extraction_method}, chars: {len(ocr_text)}")
                
                # 10. 执行版式解析和合同类型识别
                if ocr_text:
                    try:
                        logger.info(f"Starting layout parsing for {document_id}")
                        
                        # 识别合同类型（如果未指定）
                        if not contract_type or contract_type == 'unknown':
                            detected_type = self.layout_parser.identify_contract_type(
                                ocr_text,
                                file.filename
                            )
                            if detected_type != 'unknown':
                                contract_type = detected_type
                                logger.info(f"Contract type detected: {contract_type}")
                        
                        # 解析章节结构
                        sections = self.layout_parser.parse(ocr_text)
                        logger.info(f"Parsed {len(sections)} sections")
                        
                        # 生成章节映射表
                        section_map = self.layout_parser.generate_section_map()
                        
                        # 提取关键章节
                        key_sections = self.layout_parser.extract_key_sections(ocr_text)
                        
                        layout_info = {
                            'total_sections': len(sections),
                            'section_map': section_map,
                            'key_sections': list(key_sections.keys()),
                            'contract_type_detected': contract_type
                        }
                        
                        logger.info(f"Layout parsing completed: {len(sections)} sections, {len(key_sections)} key sections")
                        
                    except Exception as e:
                        logger.error(f"Layout parsing failed: {e}", exc_info=True)
                        # 版式解析失败不影响文档上传
                
            except Exception as e:
                error_str = str(e)
                logger.error(f"OCR processing failed: {error_str}", exc_info=True)
                # OCR 失败不影响文档上传，但记录错误信息
                ocr_error_message = f"OCR处理失败: {error_str}"
                # 如果是超时错误，提供更友好的提示
                if "ReadTimeout" in error_str or "timeout" in error_str.lower():
                    ocr_error_message = "OCR处理超时（120秒），请稍后重试或联系管理员"
            
            # 11. 确定文档状态
            # 对于需要OCR的图片文件，如果OCR失败，状态设为'failed'
            needs_ocr = file_ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp', 'pdf'] if file_ext else False
            
            if needs_ocr and ocr_error_message:
                # 图片/PDF文件OCR失败
                document_status = 'failed'
            elif ocr_confidence:
                # OCR成功或文档解析成功
                document_status = 'completed'
            else:
                # 其他情况（未处理或不需要OCR）
                document_status = 'uploaded'
            
            # 处理business_id：如果为空或None，使用空字符串作为占位符
            # 空字符串表示待用户提供业务编号
            final_business_id = business_id if business_id and business_id.strip() else ''
            
            # 保存到数据库
            document = ContractDocument(
                id=document_id,
                business_id=final_business_id,  # 允许为空字符串
                contract_type=contract_type,
                file_path=file_path,
                file_hash=file_hash,
                ocr_confidence=ocr_confidence,
                content_text=ocr_text,  # 保存解析后的Markdown文本（非图片文档和图片OCR结果）
                upload_time=datetime.utcnow(),
                upload_user=upload_user,
                status=document_status
            )
            db.add(document)
            
            # 12. 记录审计日志
            audit_details = {
                'document_id': document_id,
                'filename': file.filename,
                'file_size': file_size,
                'file_hash': file_hash,
                'contract_type': contract_type
            }
            
            # 添加版式解析信息到审计日志
            if layout_info:
                audit_details['layout_info'] = layout_info
            
            audit = AuditTrail(
                business_id=business_id,
                action='document_upload',
                actor=upload_user,
                details=audit_details
            )
            db.add(audit)
            
            db.commit()
            db.refresh(document)
            
            logger.info(f"Document uploaded successfully: {document_id}")
            
            return DocumentUploadResponse(
                document_id=document_id,
                business_id=business_id,
                contract_type=contract_type,
                file_path=file_path,
                file_hash=file_hash,
                file_size=file_size,
                status=document.status,  # 使用数据库中的实际状态（可能是'completed'、'uploaded'或'failed'）
                upload_time=document.upload_time,
                content_text=document.content_text,
                ocr_confidence=document.ocr_confidence,  # 包含OCR置信度
                error_message=ocr_error_message  # 包含错误信息（如果有）
            )
            
        except Exception as e:
            logger.error(f"Error uploading document: {e}", exc_info=True)
            if db:
                db.rollback()
            raise
    
    def _detect_contract_type(self, filename: str) -> str:
        """
        根据文件名检测合同类型
        
        参数:
        - filename: 文件名
        
        返回:
        - 合同类型
        """
        filename_lower = filename.lower()
        
        # 简单的关键词匹配
        if '借款合同' in filename_lower or 'loan' in filename_lower:
            return 'loan_contract'
        elif '担保合同' in filename_lower or 'guarantee' in filename_lower:
            return 'guarantee_contract'
        elif '抵押' in filename_lower or 'mortgage' in filename_lower:
            return 'mortgage_contract'
        elif '质押' in filename_lower or 'pledge' in filename_lower:
            return 'pledge_contract'
        elif '融资合同' in filename_lower or 'financing' in filename_lower:
            return 'financing_contract'
        elif '借款凭证' in filename_lower or 'voucher' in filename_lower:
            return 'loan_voucher'
        elif '提款申请' in filename_lower or 'withdrawal' in filename_lower:
            return 'withdrawal_application'
        elif '决议' in filename_lower or 'resolution' in filename_lower:
            return 'resolution'
        elif '批复' in filename_lower or 'approval' in filename_lower:
            return 'credit_approval'
        else:
            return 'unknown'
    
    async def get_document(self, document_id: str, db: Session) -> DocumentInfo:
        """
        获取文档信息
        
        参数:
        - document_id: 文档 ID
        - db: 数据库会话
        
        返回:
        - 文档信息
        """
        document = db.query(ContractDocument).filter(
            ContractDocument.id == document_id
        ).first()
        
        if not document:
            return None
        
        return DocumentInfo.from_orm(document)
    
    async def get_documents_by_business(
        self,
        business_id: str,
        db: Session
    ) -> list[DocumentInfo]:
        """
        根据业务编号获取所有文档
        
        参数:
        - business_id: 业务编号
        - db: 数据库会话
        
        返回:
        - 文档信息列表
        """
        documents = db.query(ContractDocument).filter(
            ContractDocument.business_id == business_id
        ).order_by(ContractDocument.upload_time.desc()).all()
        
        return [DocumentInfo.from_orm(doc) for doc in documents]
    
    async def check_duplicate(
        self,
        file_hash: str,
        business_id: str,
        db: Session
    ) -> bool:
        """
        检查文件是否重复
        
        参数:
        - file_hash: 文件哈希
        - business_id: 业务编号
        - db: 数据库会话
        
        返回:
        - 是否重复
        """
        existing = db.query(ContractDocument).filter(
            ContractDocument.file_hash == file_hash,
            ContractDocument.business_id == business_id
        ).first()
        
        return existing is not None
