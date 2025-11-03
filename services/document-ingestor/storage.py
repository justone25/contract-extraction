"""
MinIO 存储管理
"""
from minio import Minio
from minio.error import S3Error
import os
import sys
import logging
from io import BytesIO
from typing import BinaryIO
from urllib.parse import quote

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from common.config import settings

logger = logging.getLogger(__name__)


class MinIOStorage:
    """MinIO 存储客户端"""
    
    def __init__(self):
        """初始化 MinIO 客户端"""
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        self.bucket_name = settings.MINIO_BUCKET
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        """确保 bucket 存在"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created bucket: {self.bucket_name}")
            else:
                logger.info(f"Bucket already exists: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"Error ensuring bucket exists: {e}")
            raise
    
    def upload_file(
        self,
        file_data: BinaryIO,
        object_name: str,
        content_type: str = "application/octet-stream",
        metadata: dict = None
    ) -> str:
        """
        上传文件到 MinIO
        
        参数:
        - file_data: 文件数据流
        - object_name: 对象名称（路径）
        - content_type: 内容类型
        - metadata: 元数据
        
        返回:
        - 文件路径
        """
        try:
            # 立即读取完整的文件内容到内存，确保数据完整性
            # 这样可以避免 file_data 对象在后续处理中被修改
            file_data.seek(0)  # 确保在开头
            file_content_bytes = file_data.read()
            file_size = len(file_content_bytes)
            
            # 验证文件内容不为空
            if file_size == 0:
                raise ValueError("Cannot upload empty file")
            
            # 创建新的 BytesIO 对象用于上传，确保数据隔离
            upload_data = BytesIO(file_content_bytes)
            
            # MinIO/S3 元数据只支持 US-ASCII 字符，需要对所有值进行编码
            logger.info(f"Processing metadata: {metadata}")
            encoded_metadata = {}
            if metadata:
                for key, value in metadata.items():
                    logger.info(f"Processing metadata key '{key}' with value type: {type(value)}")
                    if isinstance(value, str):
                        # 检查是否包含非 ASCII 字符
                        try:
                            value.encode('ascii')
                            # 如果已经是 ASCII，直接使用
                            encoded_metadata[key] = value
                            logger.debug(f"Metadata value for '{key}' is already ASCII: {value}")
                        except UnicodeEncodeError:
                            # 包含非 ASCII 字符，进行 URL 编码
                            encoded_value = quote(value, safe='')
                            encoded_metadata[key] = encoded_value
                            logger.info(f"Encoded metadata value for key '{key}': {value[:50]}... -> {encoded_value[:50]}...")
                    else:
                        # 非字符串值转换为字符串后处理
                        value_str = str(value)
                        try:
                            value_str.encode('ascii')
                            encoded_metadata[key] = value_str
                        except UnicodeEncodeError:
                            encoded_value = quote(value_str, safe='')
                            encoded_metadata[key] = encoded_value
                            logger.info(f"Encoded metadata value for key '{key}': {value_str[:50]}... -> {encoded_value[:50]}...")
            else:
                encoded_metadata = {}
            
            logger.info(f"Final encoded metadata to upload: {encoded_metadata}")
            
            # 验证所有值都是 ASCII
            for key, value in encoded_metadata.items():
                try:
                    str(value).encode('ascii')
                except UnicodeEncodeError as e:
                    logger.error(f"FATAL: Metadata value for '{key}' is not ASCII after encoding! Value: {value}")
                    raise ValueError(f"Metadata encoding failed for key '{key}': {value}") from e
            
            # 上传文件（使用独立的 BytesIO 对象，确保数据完整性）
            # 确保 upload_data 指针在开头
            upload_data.seek(0)
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=upload_data,
                length=file_size,
                content_type=content_type,
                metadata=encoded_metadata
            )
            
            file_path = f"{self.bucket_name}/{object_name}"
            logger.info(f"Uploaded file: {file_path}")
            return file_path
            
        except S3Error as e:
            logger.error(f"Error uploading file: {e}")
            raise
    
    def download_file(self, object_name: str) -> bytes:
        """
        从 MinIO 下载文件
        
        参数:
        - object_name: 对象名称
        
        返回:
        - 文件内容（字节）
        """
        try:
            response = self.client.get_object(self.bucket_name, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            return data
        except S3Error as e:
            logger.error(f"Error downloading file: {e}")
            raise
    
    def file_exists(self, object_name: str) -> bool:
        """
        检查文件是否存在
        
        参数:
        - object_name: 对象名称
        
        返回:
        - 是否存在
        """
        try:
            self.client.stat_object(self.bucket_name, object_name)
            return True
        except S3Error:
            return False
    
    def delete_file(self, object_name: str):
        """
        删除文件
        
        参数:
        - object_name: 对象名称
        """
        try:
            self.client.remove_object(self.bucket_name, object_name)
            logger.info(f"Deleted file: {object_name}")
        except S3Error as e:
            logger.error(f"Error deleting file: {e}")
            raise
    
    def get_file_url(self, object_name: str, expires: int = 3600) -> str:
        """
        获取文件的预签名 URL
        
        参数:
        - object_name: 对象名称
        - expires: 过期时间（秒）
        
        返回:
        - 预签名 URL
        """
        try:
            url = self.client.presigned_get_object(
                self.bucket_name,
                object_name,
                expires=expires
            )
            return url
        except S3Error as e:
            logger.error(f"Error generating presigned URL: {e}")
            raise
