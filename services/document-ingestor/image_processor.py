"""
图像预处理模块
"""
import cv2
import numpy as np
from PIL import Image
from io import BytesIO
import logging
from typing import Tuple, Optional

logger = logging.getLogger(__name__)


class ImageProcessor:
    """图像预处理器"""
    
    @staticmethod
    def preprocess_image(
        image_data: bytes,
        enhance: bool = True,
        deskew: bool = True,
        denoise: bool = True
    ) -> bytes:
        """
        预处理图像以提高 OCR 准确率
        
        参数:
        - image_data: 原始图像数据
        - enhance: 是否增强对比度
        - deskew: 是否校正倾斜
        - denoise: 是否去噪
        
        返回:
        - 处理后的图像数据
        """
        try:
            # 确保 image_data 是 bytes 类型
            if isinstance(image_data, BytesIO):
                image_data = image_data.getvalue()
            elif not isinstance(image_data, bytes):
                logger.warning(f"Invalid image_data type: {type(image_data)}, returning original")
                return image_data if isinstance(image_data, bytes) else b''
            
            # 读取图像
            nparr = np.frombuffer(image_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                logger.warning("Failed to decode image with cv2, trying PIL as fallback")
                # 尝试用 PIL 读取，如果能读取就转换格式
                try:
                    pil_img = Image.open(BytesIO(image_data))
                    # 转换为 RGB（如果必要）
                    if pil_img.mode != 'RGB':
                        pil_img = pil_img.convert('RGB')
                    # 转换为 numpy 数组
                    img = np.array(pil_img)
                    # PIL 使用 RGB，OpenCV 使用 BGR，需要转换
                    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                except Exception as pil_e:
                    logger.warning(f"PIL fallback also failed: {pil_e}, returning original")
                    return image_data
            
            # 转换为灰度图
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 去噪
            if denoise:
                gray = ImageProcessor._denoise(gray)
            
            # 倾斜校正
            if deskew:
                gray = ImageProcessor._deskew(gray)
            
            # 对比度增强
            if enhance:
                gray = ImageProcessor._enhance_contrast(gray)
            
            # 转换回 bytes
            success, encoded = cv2.imencode('.png', gray)
            if not success:
                logger.warning("Failed to encode processed image, returning original")
                return image_data
            
            return encoded.tobytes()
            
        except Exception as e:
            logger.error(f"Image preprocessing error: {e}", exc_info=True)
            return image_data
    
    @staticmethod
    def _denoise(image: np.ndarray) -> np.ndarray:
        """
        去噪
        
        参数:
        - image: 灰度图像
        
        返回:
        - 去噪后的图像
        """
        try:
            # 使用非局部均值去噪
            denoised = cv2.fastNlMeansDenoising(image, None, 10, 7, 21)
            return denoised
        except Exception as e:
            logger.warning(f"Denoising failed: {e}")
            return image
    
    @staticmethod
    def _deskew(image: np.ndarray) -> np.ndarray:
        """
        倾斜校正
        
        参数:
        - image: 灰度图像
        
        返回:
        - 校正后的图像
        """
        try:
            # 二值化
            _, binary = cv2.threshold(
                image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
            )
            
            # 计算倾斜角度
            coords = np.column_stack(np.where(binary > 0))
            if len(coords) < 10:
                return image
            
            angle = cv2.minAreaRect(coords)[-1]
            
            # 调整角度
            if angle < -45:
                angle = 90 + angle
            elif angle > 45:
                angle = angle - 90
            
            # 如果倾斜角度很小，不需要校正
            if abs(angle) < 0.5:
                return image
            
            # 旋转图像
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(
                image, M, (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE
            )
            
            logger.info(f"Deskewed image by {angle:.2f} degrees")
            return rotated
            
        except Exception as e:
            logger.warning(f"Deskewing failed: {e}")
            return image
    
    @staticmethod
    def _enhance_contrast(image: np.ndarray) -> np.ndarray:
        """
        增强对比度
        
        参数:
        - image: 灰度图像
        
        返回:
        - 增强后的图像
        """
        try:
            # 使用 CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(image)
            return enhanced
        except Exception as e:
            logger.warning(f"Contrast enhancement failed: {e}")
            return image
    
    @staticmethod
    def convert_to_image_format(
        image_data: bytes,
        target_format: str = 'PNG'
    ) -> bytes:
        """
        转换图像格式
        
        参数:
        - image_data: 原始图像数据
        - target_format: 目标格式（PNG、JPEG等）
        
        返回:
        - 转换后的图像数据
        """
        try:
            # 确保 image_data 是 bytes 类型
            if isinstance(image_data, BytesIO):
                image_data = image_data.getvalue()
            elif not isinstance(image_data, bytes):
                logger.warning(f"Invalid image_data type in convert_to_image_format: {type(image_data)}")
                return image_data if isinstance(image_data, bytes) else b''
            
            img = Image.open(BytesIO(image_data))
            # 确保图片加载完成
            img.load()
            output = BytesIO()
            img.save(output, format=target_format)
            return output.getvalue()
        except Exception as e:
            logger.error(f"Image format conversion error: {e}", exc_info=True)
            return image_data if isinstance(image_data, bytes) else b''
    
    @staticmethod
    def resize_if_needed(
        image_data: bytes,
        max_size: Tuple[int, int] = (4096, 4096)
    ) -> bytes:
        """
        如果图像过大，调整大小
        
        参数:
        - image_data: 原始图像数据
        - max_size: 最大尺寸 (width, height)
        
        返回:
        - 调整后的图像数据
        """
        # 保存原始数据，确保在失败时能返回
        original_bytes = None
        try:
            # 确保 image_data 是 bytes 类型
            if isinstance(image_data, BytesIO):
                original_bytes = image_data.getvalue()
                image_data = original_bytes
            elif isinstance(image_data, bytes):
                original_bytes = image_data
            else:
                logger.warning(f"Invalid image_data type in resize_if_needed: {type(image_data)}")
                return image_data if isinstance(image_data, bytes) else b''
            
            # 验证数据不为空
            if not image_data or len(image_data) == 0:
                logger.warning("Image data is empty in resize_if_needed")
                return original_bytes if original_bytes else b''
            
            # 尝试用 PIL 打开图片
            try:
                img = Image.open(BytesIO(image_data))
                # 确保图片加载完成
                img.load()
            except Exception as img_error:
                logger.warning(f"Failed to open image in resize_if_needed: {img_error}, returning original")
                return original_bytes if original_bytes else b''
            
            # 检查是否需要调整
            if img.width <= max_size[0] and img.height <= max_size[1]:
                return original_bytes if original_bytes else image_data
            
            # 计算缩放比例
            ratio = min(max_size[0] / img.width, max_size[1] / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            
            # 调整大小
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            
            # 转换回 bytes
            output = BytesIO()
            # 保存时使用原始格式，如果没有格式信息则使用 PNG
            save_format = img.format if img.format else 'PNG'
            # 如果原始格式不支持，使用 PNG
            if save_format not in ['PNG', 'JPEG', 'JPG', 'WEBP']:
                save_format = 'PNG'
            img.save(output, format=save_format)
            
            result = output.getvalue()
            # 验证结果不为空
            if result and len(result) > 0:
                logger.info(f"Resized image from {img.width}x{img.height} to {new_size[0]}x{new_size[1]}")
                return result
            else:
                logger.warning("Resize result is empty, returning original")
                return original_bytes if original_bytes else image_data
            
        except Exception as e:
            logger.error(f"Image resize error: {e}", exc_info=True)
            # 如果调整大小失败，返回原始数据
            if original_bytes:
                return original_bytes
            elif isinstance(image_data, bytes):
                return image_data
            elif isinstance(image_data, BytesIO):
                return image_data.getvalue()
            else:
                logger.error(f"Cannot return image_data, invalid type: {type(image_data)}")
                return b''
    
    @staticmethod
    def detect_document_regions(image_data: bytes) -> list:
        """
        检测文档区域（用于多页扫描件）
        
        参数:
        - image_data: 图像数据
        
        返回:
        - 区域列表 [(x, y, w, h), ...]
        """
        try:
            # 确保 image_data 是 bytes 类型
            if isinstance(image_data, BytesIO):
                image_data = image_data.getvalue()
            elif not isinstance(image_data, bytes):
                logger.warning(f"Invalid image_data type in detect_document_regions: {type(image_data)}")
                return []
            
            nparr = np.frombuffer(image_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                return []
            
            # 转换为灰度图
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 二值化
            _, binary = cv2.threshold(
                gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
            )
            
            # 查找轮廓
            contours, _ = cv2.findContours(
                binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            # 过滤小轮廓
            min_area = img.shape[0] * img.shape[1] * 0.01  # 至少1%的图像面积
            regions = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > min_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    regions.append((x, y, w, h))
            
            return regions
            
        except Exception as e:
            logger.error(f"Document region detection error: {e}")
            return []
