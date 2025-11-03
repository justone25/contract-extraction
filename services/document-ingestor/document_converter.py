"""
文档转换器 - 处理各种文档格式的转换
支持 WPS、DOC、DOCX 等格式转换为 Markdown
"""
import sys
import os
import logging
import re
from typing import Dict, Any, Optional
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    # 尝试导入 python-docx（用于处理 DOCX）
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    logger.warning("python-docx not available, using fallback method for DOCX")
    DOCX_AVAILABLE = False

try:
    # 尝试导入 pywin32（用于 Windows 平台处理旧版 DOC）
    import win32com.client
    WIN32_AVAILABLE = True
except ImportError:
    logger.info("pywin32 not available, DOC conversion limited")
    WIN32_AVAILABLE = False

from markdown_converter import MarkdownConverter


class DocumentConverter:
    """文档转换器"""

    def __init__(self):
        """初始化转换器"""
        self.markdown_converter = MarkdownConverter()

    async def convert_document(
        self,
        file_data: bytes,
        file_type: str,
        filename: str = None
    ) -> Dict[str, Any]:
        """
        转换文档为 Markdown 格式

        参数:
        - file_data: 文件数据
        - file_type: 文件类型
        - filename: 文件名

        返回:
        - 转换结果字典
        """
        try:
            logger.info(f"Converting {file_type} document to Markdown")

            if file_type == 'docx':
                return await self._convert_docx(file_data)
            elif file_type == 'doc':
                return await self._convert_doc(file_data, filename)
            elif file_type in ['wps', 'et', 'dps']:
                return await self._convert_wps(file_data, file_type)
            elif file_type == 'rtf':
                return await self._convert_rtf(file_data)
            else:
                raise ValueError(f"Unsupported document type: {file_type}")

        except Exception as e:
            logger.error(f"Document conversion error: {e}", exc_info=True)
            raise

    async def _convert_docx(self, docx_data: bytes) -> Dict[str, Any]:
        """
        转换 DOCX 文档

        参数:
        - docx_data: DOCX 文件数据

        返回:
        - 转换结果
        """
        try:
            if DOCX_AVAILABLE:
                return await self._convert_docx_with_library(docx_data)
            else:
                return await self._convert_docx_fallback(docx_data)

        except Exception as e:
            logger.error(f"DOCX conversion failed: {e}", exc_info=True)
            raise

    async def _convert_docx_with_library(self, docx_data: bytes) -> Dict[str, Any]:
        """使用 python-docx 库转换 DOCX"""
        try:
            # 保存到临时文件
            with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as temp_file:
                temp_file.write(docx_data)
                temp_path = temp_file.name

            try:
                # 打开文档
                doc = Document(temp_path)

                # 提取文本
                paragraphs = []
                for paragraph in doc.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        paragraphs.append(text)

                # 提取表格
                tables = []
                for table in doc.tables:
                    table_data = []
                    for row in table.rows:
                        row_data = [cell.text.strip() for cell in row.cells]
                        table_data.append(row_data)
                    tables.append(table_data)

                # 合并所有文本
                full_text = '\n'.join(paragraphs)
                if tables:
                    full_text += '\n\n## 表格信息\n'
                    for i, table in enumerate(tables):
                        full_text += f'\n### 表格 {i+1}\n'
                        for row in table:
                            full_text += '| ' + ' | '.join(row) + ' |\n'

                # 转换为 Markdown
                markdown_text = self.markdown_converter.convert_to_markdown(full_text, 'contract')

                # 提取关键信息
                key_info = self.markdown_converter.extract_key_info(full_text)

                return {
                    "text": markdown_text,
                    "raw_text": full_text,
                    "paragraphs": paragraphs,
                    "tables": tables,
                    "confidence": 1.0,
                    "extraction_method": "docx_library",
                    "key_info": key_info,
                    "total_chars": len(full_text)
                }

            finally:
                # 清理临时文件
                if os.path.exists(temp_path):
                    os.unlink(temp_path)

        except Exception as e:
            logger.error(f"DOCX library conversion failed: {e}", exc_info=True)
            raise

    async def _convert_docx_fallback(self, docx_data: bytes) -> Dict[str, Any]:
        """回退方法：手动解析 DOCX"""
        try:
            with ZipFile(BytesIO(docx_data)) as docx_zip:
                try:
                    document_xml = docx_zip.read('word/document.xml')
                except KeyError:
                    raise ValueError("DOCX 文件缺少 word/document.xml 内容，无法解析。")

            tree = ET.fromstring(document_xml)
            namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            paragraphs = []

            for paragraph in tree.findall('.//w:p', namespace):
                texts = []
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

            full_text = '\n'.join(paragraphs)
            markdown_text = self.markdown_converter.convert_to_markdown(full_text, 'contract')
            key_info = self.markdown_converter.extract_key_info(full_text)

            return {
                "text": markdown_text,
                "raw_text": full_text,
                "paragraphs": paragraphs,
                "confidence": 1.0,
                "extraction_method": "docx_fallback",
                "key_info": key_info,
                "total_chars": len(full_text)
            }

        except Exception as e:
            logger.error(f"DOCX fallback conversion failed: {e}", exc_info=True)
            raise

    async def _convert_doc(self, doc_data: bytes, filename: str = None) -> Dict[str, Any]:
        """
        转换 DOC 文档（旧版 Word 格式）

        参数:
        - doc_data: DOC 文件数据
        - filename: 文件名

        返回:
        - 转换结果
        """
        try:
            if WIN32_AVAILABLE and sys.platform == 'win32':
                return await self._convert_doc_windows(doc_data)
            else:
                # 尝试使用 antiword 或其他工具
                return await self._convert_doc_linux(doc_data, filename)

        except Exception as e:
            logger.error(f"DOC conversion failed: {e}", exc_info=True)
            # 提供友好的错误信息
            raise ValueError(
                "无法处理 .doc 格式文件。建议：\n"
                "1. 将文件转换为 .docx 格式后重新上传\n"
                "2. 或者将文件另存为 PDF 格式\n"
                "3. 或者使用 WPS Office 打开后另存为 .docx 格式"
            )

    async def _convert_doc_windows(self, doc_data: bytes) -> Dict[str, Any]:
        """使用 Windows COM 接口转换 DOC"""
        try:
            # 保存到临时文件
            with tempfile.NamedTemporaryFile(suffix='.doc', delete=False) as temp_file:
                temp_file.write(doc_data)
                temp_path = temp_file.name

            try:
                # 使用 Word COM 接口
                word = win32com.client.Dispatch("Word.Application")
                word.Visible = False

                # 打开文档
                doc = word.Documents.Open(temp_path)
                text = doc.Content.Text

                doc.Close()
                word.Quit()

                # 转换为 Markdown
                markdown_text = self.markdown_converter.convert_to_markdown(text, 'contract')
                key_info = self.markdown_converter.extract_key_info(text)

                return {
                    "text": markdown_text,
                    "raw_text": text,
                    "confidence": 0.95,
                    "extraction_method": "doc_com",
                    "key_info": key_info,
                    "total_chars": len(text)
                }

            finally:
                # 清理临时文件
                if os.path.exists(temp_path):
                    os.unlink(temp_path)

        except Exception as e:
            logger.error(f"DOC Windows conversion failed: {e}", exc_info=True)
            raise

    async def _convert_doc_linux(self, doc_data: bytes, filename: str = None) -> Dict[str, Any]:
        """在 Linux 环境下转换 DOC（使用 antiword 或其他工具）"""
        try:
            # 检查是否有 antiword
            try:
                subprocess.run(['antiword', '--version'], capture_output=True, check=True)
                return await self._convert_doc_antiword(doc_data)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

            # 检查是否有 catdoc
            try:
                subprocess.run(['catdoc', '--version'], capture_output=True, check=True)
                return await self._convert_doc_catdoc(doc_data)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

            # 如果没有可用的工具，抛出友好的错误
            raise ValueError(
                "系统缺少 DOC 文件处理工具。请安装以下工具之一：\n"
                "- Ubuntu/Debian: sudo apt-get install antiword catdoc\n"
                "- CentOS/RHEL: sudo yum install antiword catdoc\n"
                "- 或者将文件转换为 .docx 或 PDF 格式后重新上传"
            )

        except Exception as e:
            logger.error(f"DOC Linux conversion failed: {e}", exc_info=True)
            raise

    async def _convert_doc_antiword(self, doc_data: bytes) -> Dict[str, Any]:
        """使用 antiword 转换 DOC"""
        with tempfile.NamedTemporaryFile(suffix='.doc', delete=False) as temp_file:
            temp_file.write(doc_data)
            temp_path = temp_file.name

        try:
            # 使用 antiword 提取文本
            result = subprocess.run(
                ['antiword', temp_path],
                capture_output=True,
                text=True,
                encoding='utf-8'
            )

            if result.returncode != 0:
                raise ValueError(f"antiword failed: {result.stderr}")

            text = result.stdout
            markdown_text = self.markdown_converter.convert_to_markdown(text, 'contract')
            key_info = self.markdown_converter.extract_key_info(text)

            return {
                "text": markdown_text,
                "raw_text": text,
                "confidence": 0.90,
                "extraction_method": "doc_antiword",
                "key_info": key_info,
                "total_chars": len(text)
            }

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    async def _convert_doc_catdoc(self, doc_data: bytes) -> Dict[str, Any]:
        """使用 catdoc 转换 DOC"""
        with tempfile.NamedTemporaryFile(suffix='.doc', delete=False) as temp_file:
            temp_file.write(doc_data)
            temp_path = temp_file.name

        try:
            # 使用 catdoc 提取文本
            result = subprocess.run(
                ['catdoc', temp_path],
                capture_output=True,
                text=True,
                encoding='utf-8'
            )

            if result.returncode != 0:
                raise ValueError(f"catdoc failed: {result.stderr}")

            text = result.stdout
            markdown_text = self.markdown_converter.convert_to_markdown(text, 'contract')
            key_info = self.markdown_converter.extract_key_info(text)

            return {
                "text": markdown_text,
                "raw_text": text,
                "confidence": 0.90,
                "extraction_method": "doc_catdoc",
                "key_info": key_info,
                "total_chars": len(text)
            }

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    async def _convert_wps(self, wps_data: bytes, file_type: str) -> Dict[str, Any]:
        """
        转换 WPS 文档

        参数:
        - wps_data: WPS 文件数据
        - file_type: 文件类型 (wps, et, dps)

        返回:
        - 转换结果
        """
        try:
            # WPS 文档通常是基于 OOXML 的，可以尝试用 DOCX 的方法解析
            logger.info(f"Attempting to convert WPS {file_type} document")

            # 对于 WPS 文档，首先尝试直接解析
            try:
                with ZipFile(BytesIO(wps_data)) as wps_zip:
                    # 尝试找到文档内容
                    document_files = [
                        'word/document.xml',
                        'content.xml',
                        'document.xml'
                    ]

                    document_xml = None
                    for doc_file in document_files:
                        try:
                            document_xml = wps_zip.read(doc_file)
                            logger.info(f"Found WPS document content in {doc_file}")
                            break
                        except KeyError:
                            continue

                    if not document_xml:
                        raise ValueError("无法解析 WPS 文档内容")

                # 解析 XML
                tree = ET.fromstring(document_xml)
                namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                paragraphs = []

                for paragraph in tree.findall('.//w:p', namespace):
                    texts = []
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

                full_text = '\n'.join(paragraphs)
                markdown_text = self.markdown_converter.convert_to_markdown(full_text, 'contract')
                key_info = self.markdown_converter.extract_key_info(full_text)

                return {
                    "text": markdown_text,
                    "raw_text": full_text,
                    "paragraphs": paragraphs,
                    "confidence": 0.95,
                    "extraction_method": f"wps_{file_type}",
                    "key_info": key_info,
                    "total_chars": len(full_text)
                }

            except Exception as e:
                logger.warning(f"WPS direct parsing failed: {e}")

                # 如果直接解析失败，提供友好的错误信息
                raise ValueError(
                    f"无法处理 WPS {file_type.upper()} 文件。建议：\n"
                    "1. 使用 WPS Office 打开文件\n"
                    "2. 另存为 .docx 或 .pdf 格式\n"
                    "3. 重新上传转换后的文件"
                )

        except Exception as e:
            logger.error(f"WPS conversion failed: {e}", exc_info=True)
            raise

    async def _convert_rtf(self, rtf_data: bytes) -> Dict[str, Any]:
        """
        转换 RTF 文档

        参数:
        - rtf_data: RTF 文件数据

        返回:
        - 转换结果
        """
        try:
            # 检查是否有 unrtf 工具
            try:
                subprocess.run(['unrtf', '--version'], capture_output=True, check=True)
                return await self._convert_rtf_unrtf(rtf_data)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

            # 如果没有工具，尝试简单的文本提取
            return await self._convert_rtf_simple(rtf_data)

        except Exception as e:
            logger.error(f"RTF conversion failed: {e}", exc_info=True)
            raise

    async def _convert_rtf_unrtf(self, rtf_data: bytes) -> Dict[str, Any]:
        """使用 unrtf 工具转换 RTF"""
        with tempfile.NamedTemporaryFile(suffix='.rtf', delete=False) as temp_file:
            temp_file.write(rtf_data)
            temp_path = temp_file.name

        try:
            # 使用 unrtf 转换
            result = subprocess.run(
                ['unrtf', '--text', temp_path],
                capture_output=True,
                text=True,
                encoding='utf-8'
            )

            if result.returncode != 0:
                raise ValueError(f"unrtf failed: {result.stderr}")

            text = result.stdout
            markdown_text = self.markdown_converter.convert_to_markdown(text, 'contract')
            key_info = self.markdown_converter.extract_key_info(text)

            return {
                "text": markdown_text,
                "raw_text": text,
                "confidence": 0.85,
                "extraction_method": "rtf_unrtf",
                "key_info": key_info,
                "total_chars": len(text)
            }

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    async def _convert_rtf_simple(self, rtf_data: bytes) -> Dict[str, Any]:
        """简单的 RTF 文本提取"""
        try:
            # 简单的 RTF 解析（移除格式标记）
            text = rtf_data.decode('utf-8', errors='ignore')

            # 移除 RTF 控制字
            text = re.sub(r'\\[a-zA-Z]+\d*', '', text)  # 移除控制字
            text = re.sub(r'[{}]', '', text)  # 移除大括号
            text = re.sub(r'\n\s*\n', '\n\n', text)  # 清理多余换行

            markdown_text = self.markdown_converter.convert_to_markdown(text, 'contract')
            key_info = self.markdown_converter.extract_key_info(text)

            return {
                "text": markdown_text,
                "raw_text": text,
                "confidence": 0.70,
                "extraction_method": "rtf_simple",
                "key_info": key_info,
                "total_chars": len(text)
            }

        except Exception as e:
            logger.error(f"Simple RTF conversion failed: {e}", exc_info=True)
            raise