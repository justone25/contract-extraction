"""
工具函数
"""
import hashlib
import uuid
from datetime import datetime
from typing import BinaryIO
import logging

logger = logging.getLogger(__name__)


def generate_document_id() -> str:
    """生成文档 ID"""
    return f"DOC{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:8].upper()}"


def calculate_file_hash(file_data: BinaryIO) -> str:
    """
    计算文件哈希值（SHA256）
    
    参数:
    - file_data: 文件数据流
    
    返回:
    - 哈希值（十六进制字符串）
    """
    sha256_hash = hashlib.sha256()
    
    # 重置文件指针到开头
    file_data.seek(0)
    
    # 分块读取文件计算哈希
    for byte_block in iter(lambda: file_data.read(4096), b""):
        sha256_hash.update(byte_block)
    
    # 重置文件指针到开头
    file_data.seek(0)
    
    return sha256_hash.hexdigest()


def get_file_extension(filename: str) -> str:
    """
    获取文件扩展名
    
    参数:
    - filename: 文件名
    
    返回:
    - 扩展名（小写，不含点）
    """
    if '.' in filename:
        return filename.rsplit('.', 1)[1].lower()
    return ''


def is_supported_file_type(filename: str) -> bool:
    """
    检查是否为支持的文件类型

    参数:
    - filename: 文件名

    返回:
    - 是否支持
    """
    supported_extensions = {
        'pdf', 'doc', 'docx', 'wps', 'et', 'dps',  # WPS 系列格式
        'jpg', 'jpeg', 'png', 'tif', 'tiff', 'bmp',  # 图片格式
        'rtf'  # 富文本格式
    }
    ext = get_file_extension(filename)
    return ext in supported_extensions


def get_content_type(filename: str) -> str:
    """
    根据文件名获取 Content-Type

    参数:
    - filename: 文件名

    返回:
    - Content-Type
    """
    ext = get_file_extension(filename)

    content_types = {
        'pdf': 'application/pdf',
        'doc': 'application/msword',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'wps': 'application/wps-office.doc',  # WPS 文档
        'et': 'application/wps-office.et',    # WPS 表格
        'dps': 'application/wps-office.dps',  # WPS 演示
        'rtf': 'application/rtf',             # 富文本
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'tif': 'image/tiff',
        'tiff': 'image/tiff',
        'bmp': 'image/bmp'
    }

    return content_types.get(ext, 'application/octet-stream')


def generate_object_name(business_id: str, document_id: str, filename: str) -> str:
    """
    生成 MinIO 对象名称（存储路径）
    
    参数:
    - business_id: 业务编号
    - document_id: 文档 ID
    - filename: 原始文件名
    
    返回:
    - 对象名称
    """
    ext = get_file_extension(filename)
    date_path = datetime.now().strftime('%Y/%m/%d')
    return f"{date_path}/{business_id}/{document_id}.{ext}"


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    参数:
    - size_bytes: 字节数
    
    返回:
    - 格式化的大小字符串
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"
