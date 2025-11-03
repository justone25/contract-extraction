"""
OCR 处理服务
"""
import sys
import os
import logging
from typing import List, Dict, Any, Optional
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import fitz  # PyMuPDF
import re

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ocr_client import DeepSeekOCRClient, get_ocr_client
from image_processor import ImageProcessor
from document_converter import DocumentConverter

logger = logging.getLogger(__name__)


class OCRService:
    """OCR 处理服务"""

    def __init__(self, ocr_client: Optional[DeepSeekOCRClient] = None):
        """
        初始化 OCR 服务

        参数:
        - ocr_client: OCR 客户端（可选，默认使用全局客户端）
        """
        self.ocr_client = ocr_client or get_ocr_client()
        self.image_processor = ImageProcessor()
        self.document_converter = DocumentConverter()
    
    async def process_document(
        self,
        file_data: bytes,
        file_type: str,
        contract_type: str = "contract",
        preprocess: bool = True,
        file_url: Optional[str] = None,
        filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        处理文档并执行 OCR 或文档转换

        参数:
        - file_data: 文件数据
        - file_type: 文件类型（pdf、image、docx、doc、wps等）
        - contract_type: 合同类型
        - preprocess: 是否预处理图像
        - file_url: 文件公网URL（用于OCR服务）
        - filename: 文件名

        返回:
        - 处理结果字典，包含 Markdown 格式文本
        """
        try:
            # 对于需要文档转换的格式，使用文档转换器
            if file_type in ['docx', 'doc', 'wps', 'et', 'dps', 'rtf']:
                logger.info(f"Processing document format: {file_type}")
                result = await self.document_converter.convert_document(
                    file_data, file_type, filename
                )
                # 添加文档类型信息
                result['document_type'] = file_type
                result['contract_type'] = contract_type
                return result

            # 对于需要 OCR 的格式，使用 OCR 处理
            elif file_type == 'pdf':
                result = await self._process_pdf(file_data, contract_type, preprocess, file_url=file_url)
            elif file_type in ['jpg', 'jpeg', 'png', 'tif', 'tiff', 'bmp']:
                result = await self._process_image(file_data, contract_type, preprocess, file_url=file_url)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")

            # DeepSeek OCR 已经返回 Markdown 格式，不需要额外转换
            # 但是对于非 OCR 处理的文档格式（DOCX、DOC等），我们需要转换为 Markdown
            if result.get('extraction_method') in ['docx_library', 'docx_fallback', 'doc_com', 'doc_antiword', 'doc_catdoc']:
                # 对文档解析结果进行 Markdown 转换
                if result.get('text'):
                    markdown_text = self.document_converter.markdown_converter.convert_to_markdown(
                        result['text'], contract_type
                    )
                    result['markdown_text'] = markdown_text
                    result['extraction_method'] = f"doc_markdown_{result.get('extraction_method', 'unknown')}"

            return result

        except Exception as e:
            logger.error(f"Document processing error: {e}", exc_info=True)
            raise
    
    async def _process_docx(self, docx_data: bytes) -> Dict[str, Any]:
        """
        处理 DOCX 文档（无需 OCR，直接解析文本）
        
        参数:
        - docx_data: DOCX 文件数据
        
        返回:
        - 文本提取结果
        """
        try:
            with ZipFile(BytesIO(docx_data)) as docx_zip:
                try:
                    document_xml = docx_zip.read('word/document.xml')
                except KeyError:
                    raise ValueError("DOCX 文件缺少 word/document.xml 内容，无法解析。")
        except Exception as e:
            logger.error(f"Failed to open DOCX file: {e}", exc_info=True)
            raise
        
        try:
            tree = ET.fromstring(document_xml)
        except ET.ParseError as e:
            logger.error(f"Failed to parse DOCX XML: {e}", exc_info=True)
            raise ValueError("无法解析 DOCX 文档内容，请确认文件未损坏。") from e
        
        namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        paragraphs: List[str] = []
        
        for paragraph in tree.findall('.//w:p', namespace):
            texts: List[str] = []
            for node in paragraph.iter():
                tag = node.tag.split('}')[-1]
                if tag == 't' and node.text:
                    texts.append(node.text)
                elif tag == 'tab':
                    texts.append('\t')
                elif tag == 'br':
                    texts.append('\n')
            paragraph_text = ''.join(texts).strip()
            if paragraph_text:
                paragraphs.append(paragraph_text)
        
        full_text = '\n'.join(paragraphs).strip()
        total_chars = len(full_text)
        confidence = 1.0 if total_chars > 0 else 0.0
        
        logger.info(f"DOCX parsing completed: {total_chars} characters extracted")
        
        return {
            "text": full_text,
            "pages": [
                {
                    "page_number": 1,
                    "text": full_text,
                    "confidence": confidence,
                    "char_count": total_chars
                }
            ],
            "total_pages": 1,
            "confidence": confidence,
            "total_chars": total_chars,
            "extraction_method": "docx_parser"
        }
    
    async def _process_pdf(
        self,
        pdf_data: bytes,
        contract_type: str,
        preprocess: bool,
        file_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        处理 PDF 文档
        
        参数:
        - pdf_data: PDF 数据
        - contract_type: 合同类型
        - preprocess: 是否预处理
        
        返回:
        - OCR 结果
        """
        try:
            # 打开 PDF
            pdf_document = fitz.open(stream=pdf_data, filetype="pdf")
            total_pages = len(pdf_document)
            
            logger.info(f"Processing PDF with {total_pages} pages")
            
            # 处理每一页
            pages_result = []
            all_text = []
            total_confidence = 0.0
            
            for page_num in range(total_pages):
                page = pdf_document[page_num]
                
                # 将页面转换为图像
                # 使用较高的 DPI 以获得更好的 OCR 效果
                mat = fitz.Matrix(2.0, 2.0)  # 2x zoom = 144 DPI
                pix = page.get_pixmap(matrix=mat)
                
                # 转换为 bytes
                img_data = pix.tobytes("png")
                
                # 预处理图像
                if preprocess:
                    img_data = self.image_processor.preprocess_image(
                        img_data,
                        enhance=True,
                        deskew=True,
                        denoise=True
                    )
                
                # OCR 识别
                logger.info(f"OCR processing page {page_num + 1}/{total_pages}")
                ocr_result = await self.ocr_client.recognize_document(
                    img_data,
                    document_type=contract_type
                )
                
                page_text = ocr_result.get("text", "")
                page_confidence = ocr_result.get("confidence", 0.0)
                
                pages_result.append({
                    "page_number": page_num + 1,
                    "text": page_text,
                    "confidence": page_confidence,
                    "char_count": len(page_text)
                })
                
                all_text.append(page_text)
                total_confidence += page_confidence
            
            pdf_document.close()
            
            # 计算平均置信度
            avg_confidence = total_confidence / total_pages if total_pages > 0 else 0.0
            
            # 合并所有文本
            full_text = "\n\n".join(all_text)
            
            logger.info(f"PDF OCR completed: {len(full_text)} characters, confidence: {avg_confidence:.2f}")
            
            return {
                "text": full_text,
                "pages": pages_result,
                "total_pages": total_pages,
                "confidence": avg_confidence,
                "total_chars": len(full_text)
            }
            
        except Exception as e:
            logger.error(f"PDF processing error: {e}", exc_info=True)
            raise
    
    async def _process_image(
        self,
        image_data: bytes,
        contract_type: str,
        preprocess: bool,
        file_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        处理图像文件
        
        参数:
        - image_data: 图像数据
        - contract_type: 合同类型
        - preprocess: 是否预处理
        
        返回:
        - OCR 结果
        """
        try:
            # 确保 image_data 是 bytes 类型，保存原始数据作为备份
            from io import BytesIO
            if isinstance(image_data, BytesIO):
                original_image_data = image_data.getvalue()
            elif isinstance(image_data, bytes):
                original_image_data = image_data
            else:
                logger.error(f"Invalid image_data type: {type(image_data)}")
                raise ValueError(f"image_data must be bytes or BytesIO, got {type(image_data)}")
            
            # 预处理图像（如果失败，使用原始数据）
            processed_image_data = original_image_data
            if preprocess:
                try:
                    preprocessed = self.image_processor.preprocess_image(
                        original_image_data,
                        enhance=True,
                        deskew=True,
                        denoise=True
                    )
                    # 确保预处理返回的是 bytes
                    if isinstance(preprocessed, bytes) and len(preprocessed) > 0:
                        processed_image_data = preprocessed
                    else:
                        logger.warning("Image preprocessing returned invalid data, using original")
                        processed_image_data = original_image_data
                except Exception as e:
                    logger.warning(f"Image preprocessing failed: {e}, using original image")
                    processed_image_data = original_image_data
            
            # 调整大小（如果需要，如果失败，使用当前数据）
            try:
                resized = self.image_processor.resize_if_needed(processed_image_data)
                # 确保 resize 返回的是 bytes
                if isinstance(resized, bytes) and len(resized) > 0:
                    image_data = resized
                else:
                    logger.warning("Image resize returned invalid data, using preprocessed/original")
                    image_data = processed_image_data
            except Exception as e:
                logger.warning(f"Image resize failed: {e}, using preprocessed/original image")
                image_data = processed_image_data
            
            # OCR 识别
            logger.info("OCR processing image")
            ocr_result = await self.ocr_client.recognize_document(
                image_data,
                document_type=contract_type,
                image_url=file_url
            )
            
            text = ocr_result.get("text", "")
            confidence = ocr_result.get("confidence", 0.0)
            
            logger.info(f"Image OCR completed: {len(text)} characters, confidence: {confidence:.2f}")
            
            return {
                "text": text,
                "pages": [
                    {
                        "page_number": 1,
                        "text": text,
                        "confidence": confidence,
                        "char_count": len(text)
                    }
                ],
                "total_pages": 1,
                "confidence": confidence,
                "total_chars": len(text)
            }
            
        except Exception as e:
            logger.error(f"Image processing error: {e}", exc_info=True)
            raise
    
    async def extract_specific_field(
        self,
        image_data: bytes,
        field_query: str
    ) -> Dict[str, Any]:
        """
        提取特定字段（使用 grounding 模式）
        
        参数:
        - image_data: 图像数据
        - field_query: 字段查询（如"提取贷款金额"）
        
        返回:
        - 提取结果
        """
        try:
            result = await self.ocr_client.recognize_with_grounding(
                image_data,
                query=field_query
            )
            return result
        except Exception as e:
            logger.error(f"Field extraction error: {e}", exc_info=True)
            raise
    
    async def health_check(self) -> bool:
        """
        检查 OCR 服务健康状态
        
        返回:
        - 是否健康
        """
        return await self.ocr_client.health_check()
