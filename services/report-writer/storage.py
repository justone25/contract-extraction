"""
存储服务（MinIO）
复用 document-ingestor 的存储服务
"""
import sys
import os
from minio import Minio
from minio.error import S3Error
from io import BytesIO
from typing import BinaryIO
import logging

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
            # 获取文件大小
            file_data.seek(0, 2)  # 移动到文件末尾
            file_size = file_data.tell()
            file_data.seek(0)  # 回到文件开头
            
            # 上传文件
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=file_data,
                length=file_size,
                content_type=content_type,
                metadata=metadata or {}
            )
            
            file_path = f"{self.bucket_name}/{object_name}"
            logger.info(f"Uploaded file: {file_path}")
            return file_path
            
        except S3Error as e:
            logger.error(f"Error uploading file: {e}")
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

