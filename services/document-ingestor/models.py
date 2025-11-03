"""
数据模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class DocumentUploadRequest(BaseModel):
    """文档上传请求"""
    business_id: str = Field(..., description="业务编号")
    contract_type: Optional[str] = Field(None, description="合同类型")
    upload_user: Optional[str] = Field(None, description="上传用户")


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    document_id: str = Field(..., description="文档ID")
    business_id: str = Field(..., description="业务编号")
    contract_type: str = Field(..., description="合同类型")
    file_path: str = Field(..., description="文件路径")
    file_hash: str = Field(..., description="文件哈希")
    file_size: int = Field(..., description="文件大小（字节）")
    status: str = Field(..., description="状态：completed=处理完成, uploaded=已上传, failed=处理失败")
    upload_time: datetime = Field(..., description="上传时间")
    content_text: Optional[str] = Field(None, description="解析后的Markdown文本内容")
    ocr_confidence: Optional[float] = Field(None, description="OCR置信度")
    error_message: Optional[str] = Field(None, description="错误信息（处理失败时）")
    
    class Config:
        from_attributes = True


class DocumentInfo(BaseModel):
    """文档信息"""
    id: str
    business_id: str
    contract_type: str
    file_path: str
    file_hash: Optional[str]
    ocr_confidence: Optional[float]
    content_text: Optional[str] = Field(None, description="解析后的Markdown文本内容")  # 添加content_text字段
    upload_time: datetime
    upload_user: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SectionInfo(BaseModel):
    """章节信息"""
    section_id: str
    title: str
    content: str
    page_range: List[int]
