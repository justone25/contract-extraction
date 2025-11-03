"""
DeepSeek OCR 客户端
支持硅基流动 API 和本地部署的 deepseek-ocr.rs 服务
"""
import httpx
import base64
import logging
import re
from typing import Optional, Dict, Any, List
from io import BytesIO
from PIL import Image
import os

logger = logging.getLogger(__name__)


class DeepSeekOCRClient:
    """
    DeepSeek OCR 客户端（OpenAI 兼容接口）
    
    注意：此 OCR 服务（硅基流动提供）只支持公网可访问的图片 URL，
    不支持 base64 编码。请确保：
    1. 配置 MINIO_PUBLIC_ENDPOINT（例如：https://minio.ljy.life）
    2. 使用 Cloudflare Tunnel 或其他方式将 MinIO 暴露到公网
    3. 图片 URL 必须可以从公网访问
    """
    
    def __init__(
        self,
        base_url: str = "https://api.siliconflow.cn/v1",
        api_key: Optional[str] = None,
        model: str = "deepseek-ai/DeepSeek-OCR",
        timeout: int = 120  # 增加超时时间到120秒，应对复杂图片的OCR处理
    ):
        """
        初始化 OCR 客户端
        
        参数:
        - base_url: OCR 服务地址（默认使用硅基流动 API）
        - api_key: API 密钥（硅基流动 API 必需）
        - model: 模型名称（默认 deepseek-ai/DeepSeek-OCR）
        - timeout: 请求超时时间（秒，默认 60 秒）
        
        注意：此客户端要求提供公网可访问的图片 URL，不支持 base64 编码
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        
        # 设置请求头
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        
        self.client = httpx.AsyncClient(timeout=timeout, headers=headers)
        
        service_type = "云服务" if api_key else "本地服务"
        logger.info(f"Initialized DeepSeek OCR client: {base_url} ({service_type}, model: {model}, timeout: {timeout}s)")
    
    async def close(self):
        """关闭客户端"""
        await self.client.aclose()
    
    def _clean_invalid_html_tags(self, text: str) -> str:
        """
        清理 OCR 返回文本中的无效 HTML 标签
        
        策略：
        1. 先尝试将有效的 HTML 表格转换为 Markdown 表格（保留结构）
        2. 然后移除空的 HTML 标签（如 <td></td>, <tr></tr>, <th></th> 等）
        3. 保留有内容的标签内的文本，但移除标签本身
        
        参数:
        - text: 原始 OCR 文本
        
        返回:
        - 清理后的文本（Markdown 格式）
        """
        if not text:
            return text
        
        # 步骤1: 尝试将有效的 HTML 表格转换为 Markdown 表格
        # 这样可以保留表格的结构信息，便于字段提取
        text = self._convert_html_tables_to_markdown(text)
        
        # 步骤2: 移除空的 HTML 标签（自闭合或成对但内容为空）
        # 这些标签不包含任何有用信息
        
        # 2.1 移除连续的空标签组合（如 <td></td><td></td>）
        text = re.sub(r'<td\s*></td>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<th\s*></th>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<tr\s*></tr>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<td\s*/>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<th\s*/>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<tr\s*/>', '', text, flags=re.IGNORECASE)
        
        # 2.2 移除只包含空白字符的标签（如 <td>   </td>）
        text = re.sub(r'<td\s*>[\s]*</td>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<th\s*>[\s]*</th>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<tr\s*>[\s]*</tr>', '', text, flags=re.IGNORECASE)
        
        # 2.3 移除其他常见的空标签
        text = re.sub(r'<div\s*></div>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<span\s*></span>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<div\s*/>', '', text, flags=re.IGNORECASE)
        text = re.sub(r'<span\s*/>', '', text, flags=re.IGNORECASE)
        
        # 步骤3: 提取有内容的 HTML 标签内的文本（但移除标签本身）
        # 这样可以保留文本内容，但移除格式标签
        # 注意：只处理非表格标签，表格已经在步骤1中处理了
        
        # 提取 <p> 标签内容
        text = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n', text, flags=re.IGNORECASE | re.DOTALL)
        # 提取 <div> 标签内容（但保留换行）
        text = re.sub(r'<div[^>]*>(.*?)</div>', r'\1\n', text, flags=re.IGNORECASE | re.DOTALL)
        # 提取 <span> 标签内容
        text = re.sub(r'<span[^>]*>(.*?)</span>', r'\1', text, flags=re.IGNORECASE | re.DOTALL)
        # 提取 <strong> 和 <b> 标签内容（转换为 Markdown 粗体）
        text = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<b[^>]*>(.*?)</b>', r'**\1**', text, flags=re.IGNORECASE | re.DOTALL)
        # 提取 <em> 和 <i> 标签内容（转换为 Markdown 斜体）
        text = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<i[^>]*>(.*?)</i>', r'*\1*', text, flags=re.IGNORECASE | re.DOTALL)
        
        # 步骤4: 保守地清理多余的空白字符（避免破坏 Markdown 格式）
        # 保护 Markdown 表格行（以 | 开头的行），避免破坏表格格式
        lines = text.split('\n')
        cleaned_lines = []
        for line in lines:
            # 如果是 Markdown 表格行，保持原样
            if re.match(r'^\s*\|', line):
                cleaned_lines.append(line)
            else:
                # 对于非表格行，清理多余的空白字符
                cleaned_line = re.sub(r'[ \t]+', ' ', line)  # 多个空格/制表符替换为单个空格
                cleaned_line = cleaned_line.strip()  # 清理首尾空白
                cleaned_lines.append(cleaned_line)
        
        text = '\n'.join(cleaned_lines)
        
        # 清理多个连续的空行（但保留表格之间的空行）
        text = re.sub(r'\n{4,}', '\n\n\n', text)  # 最多保留3个连续换行
        
        # 步骤5: 清理开头和结尾的空白
        text = text.strip()
        
        return text
    
    def _convert_html_tables_to_markdown(self, text: str) -> str:
        """
        将 HTML 表格转换为 Markdown 表格格式
        
        参数:
        - text: 包含 HTML 表格的文本
        
        返回:
        - 转换后的文本（HTML 表格已转换为 Markdown）
        """
        # 使用正则表达式匹配 HTML 表格
        # 匹配 <table>...</table> 及其内容
        def convert_table(match):
            table_html = match.group(0)
            
            # 提取表头（<th>）
            headers = re.findall(r'<th[^>]*>(.*?)</th>', table_html, flags=re.IGNORECASE | re.DOTALL)
            # 提取数据行（<tr> 中的 <td>）
            rows = []
            for tr_match in re.finditer(r'<tr[^>]*>(.*?)</tr>', table_html, flags=re.IGNORECASE | re.DOTALL):
                tr_content = tr_match.group(1)
                cells = re.findall(r'<td[^>]*>(.*?)</td>', tr_content, flags=re.IGNORECASE | re.DOTALL)
                if cells:
                    rows.append(cells)
            
            # 如果找到有效的表格结构，转换为 Markdown
            if headers or rows:
                markdown_lines = []
                
                # 如果有表头，添加表头行
                if headers:
                    # 清理表头文本
                    cleaned_headers = [self._clean_html_tag_content(h) for h in headers]
                    markdown_lines.append('| ' + ' | '.join(cleaned_headers) + ' |')
                    # 添加分隔行
                    markdown_lines.append('| ' + ' | '.join(['---'] * len(cleaned_headers)) + ' |')
                
                # 添加数据行
                for row in rows:
                    # 清理单元格文本
                    cleaned_cells = [self._clean_html_tag_content(cell) for cell in row]
                    # 确保列数一致（如果表头存在）
                    if headers and len(cleaned_cells) != len(headers):
                        # 调整列数
                        if len(cleaned_cells) < len(headers):
                            cleaned_cells.extend([''] * (len(headers) - len(cleaned_cells)))
                        else:
                            cleaned_cells = cleaned_cells[:len(headers)]
                    markdown_lines.append('| ' + ' | '.join(cleaned_cells) + ' |')
                
                return '\n'.join(markdown_lines) + '\n'
            
            # 如果不是有效表格，返回空字符串（会被后续清理步骤移除）
            return ''
        
        # 匹配并转换表格
        text = re.sub(r'<table[^>]*>.*?</table>', convert_table, text, flags=re.IGNORECASE | re.DOTALL)
        
        return text
    
    def _clean_html_tag_content(self, content: str) -> str:
        """
        清理 HTML 标签内容中的标签，只保留文本
        
        参数:
        - content: HTML 标签内容
        
        返回:
        - 清理后的纯文本
        """
        if not content:
            return ''
        
        # 移除所有 HTML 标签，只保留文本
        cleaned = re.sub(r'<[^>]+>', '', content)
        # 清理空白字符
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        # 解码 HTML 实体（如果有）
        cleaned = cleaned.replace('&nbsp;', ' ')
        cleaned = cleaned.replace('&lt;', '<')
        cleaned = cleaned.replace('&gt;', '>')
        cleaned = cleaned.replace('&amp;', '&')
        
        return cleaned
    
    def _image_to_base64(self, image_data: bytes) -> str:
        """
        将图像数据转换为 base64 data URL
        
        注意：此方法已废弃，因为 DeepSeek OCR 不支持 base64 编码。
        保留此方法仅用于可能的其他用途。
        
        参数:
        - image_data: 图像字节数据
        
        返回:
        - base64 data URL
        """
        # 确保 image_data 是 bytes 类型
        if isinstance(image_data, BytesIO):
            image_data = image_data.getvalue()
        elif not isinstance(image_data, bytes):
            logger.error(f"Invalid image_data type in _image_to_base64: {type(image_data)}")
            raise ValueError(f"image_data must be bytes or BytesIO, got {type(image_data)}")
        
        # 验证数据不为空
        if not image_data or len(image_data) == 0:
            logger.error("image_data is empty")
            raise ValueError("image_data cannot be empty")
        
        # 检测图像格式
        img_format = 'png'  # 默认格式
        try:
            img = Image.open(BytesIO(image_data))
            # 确保图片加载完成
            img.load()
            img_format = img.format.lower() if img.format else 'png'
            # 标准化格式名称
            if img_format == 'jpeg':
                img_format = 'jpg'
        except Exception as e:
            logger.warning(f"Failed to detect image format: {e}, using png")
            img_format = 'png'
        
        # 转换为 base64
        try:
            b64_data = base64.b64encode(image_data).decode('utf-8')
            return f"data:image/{img_format};base64,{b64_data}"
        except Exception as e:
            logger.error(f"Failed to encode image to base64: {e}")
            raise
    
    async def recognize_text(
        self,
        image_data: bytes,
        prompt: Optional[str] = None,
        max_tokens: int = 2048,
        remote_image_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        识别图像中的文本

        参数:
        - image_data: 图像字节数据
        - prompt: 自定义提示词（可选）
        - max_tokens: 最大生成 token 数

        返回:
        - OCR 结果字典，包含：
          - text: 识别的文本（自动过滤无效的 HTML 标签）
          - confidence: 置信度（估算）
          - raw_response: 原始响应
        """
        # 确保 image_data 是 bytes 类型
        if isinstance(image_data, BytesIO):
            image_data = image_data.getvalue()
        elif not isinstance(image_data, bytes):
            logger.error(f"Invalid image_data type in recognize_text: {type(image_data)}")
            raise ValueError(f"image_data must be bytes or BytesIO, got {type(image_data)}")
        
        # 验证数据不为空
        if not image_data or len(image_data) == 0:
            logger.error("image_data is empty in recognize_text")
            raise ValueError("image_data cannot be empty")
        
        # 默认提示词：转换为Markdown格式
        if not prompt:
            prompt = "<image>\n<|grounding|>Convert the document to markdown."

        # DeepSeek OCR（硅基流动）只支持公网可访问的图片 URL
        # 必须提供 remote_image_url，不支持 base64 编码
        if not remote_image_url:
            raise ValueError(
                "DeepSeek OCR service requires a publicly accessible image URL. "
                "Please configure MINIO_PUBLIC_ENDPOINT or provide a remote_image_url. "
                "Base64 encoding is not supported by this OCR service."
            )

        # 只使用公网 URL 方式
        attempts = [{
            "method": "public_url",
            "image_url": remote_image_url,
            "description": f"使用公网 URL: {remote_image_url}"
        }]

        for attempt in attempts:
            try:
                logger.info(f"尝试 OCR 方法: {attempt['description']}")

                # 构建请求（OpenAI 兼容格式）
                request_data = {
                    "model": self.model,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": attempt["image_url"]
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": prompt
                                }
                            ]
                        }
                    ],
                    "max_tokens": max_tokens,
                    "temperature": 0.0  # 确定性输出
                }

                # 发送请求
                logger.info(f"Sending OCR request to {self.base_url}/chat/completions")
                logger.info(f"Image size: {len(image_data)} bytes, max_tokens: {max_tokens}")
                if self.api_key:
                    logger.info("⏳ Waiting for OCR response from API...")
                else:
                    logger.info("⏳ Waiting for OCR response (local service may take longer on first run)...")

                import time
                start_time = time.time()

                response = await self.client.post(
                    f"{self.base_url}/chat/completions",
                    json=request_data
                )

                elapsed = time.time() - start_time
                logger.info(f"✓ OCR response received in {elapsed:.2f} seconds")

                response.raise_for_status()

                # 解析响应
                result = response.json()

                # 提取文本
                text = ""
                if "choices" in result and len(result["choices"]) > 0:
                    choice = result["choices"][0]
                    if "message" in choice and "content" in choice["message"]:
                        text = choice["message"]["content"]
                
                # 清理无效的 HTML 标签
                original_length = len(text)
                text = self._clean_invalid_html_tags(text)
                cleaned_length = len(text)
                if original_length != cleaned_length:
                    logger.info(f"清理了 {original_length - cleaned_length} 个无效 HTML 标签字符")

                # 估算置信度（基于响应质量）
                confidence = self._estimate_confidence(result)

                logger.info(f"✅ OCR 成功 ({attempt['method']})! 提取了 {len(text)} 字符，置信度: {confidence:.2f}")

                return {
                    "text": text,
                    "confidence": confidence,
                    "raw_response": result,
                    "method_used": attempt["method"]
                }

            except httpx.HTTPStatusError as e:
                error_msg = f"OCR 失败: HTTP {e.response.status_code}"
                error_detail = e.response.text
                logger.error(f"{error_msg} - {error_detail}")
                
                # 解析错误信息，提供更友好的提示
                if e.response.status_code == 400:
                    try:
                        error_json = e.response.json()
                        if "message" in error_json:
                            error_detail = error_json["message"]
                    except:
                        pass
                    
                    if "url should be a valid url" in error_detail.lower() or "not a valid image" in error_detail.lower():
                        logger.error(
                            f"图片 URL 无效或无法访问: {remote_image_url}\n"
                            f"请确保:\n"
                            f"1. MINIO_PUBLIC_ENDPOINT 配置正确\n"
                            f"2. Cloudflare Tunnel 正常运行\n"
                            f"3. 图片 URL 可以公网访问"
                        )
                
                raise Exception(f"OCR service error: {e.response.status_code} - {error_detail}")

            except Exception as e:
                logger.error(f"OCR 请求失败: {e}", exc_info=True)
                raise
    
    async def recognize_document(
        self,
        image_data: bytes,
        document_type: str = "contract",
        image_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        识别合同文档（针对合同优化的提示词）
        
        参数:
        - image_data: 图像字节数据
        - document_type: 文档类型
        
        返回:
        - OCR 结果（自动过滤无效的 HTML 标签）
        """
        # 统一使用 grounding 模式转换为 Markdown
        prompt = "<image>\n<|grounding|>Convert the document to markdown."
        return await self.recognize_text(image_data, prompt=prompt, max_tokens=4096, remote_image_url=image_url)
    
    async def recognize_with_grounding(
        self,
        image_data: bytes,
        query: str
    ) -> Dict[str, Any]:
        """
        使用 grounding 模式识别（提取特定信息）
        
        参数:
        - image_data: 图像字节数据
        - query: 查询内容（如"提取贷款金额"）
        
        返回:
        - OCR 结果
        """
        prompt = f"<|grounding|>{query}"
        return await self.recognize_text(image_data, prompt=prompt)
    
    def _estimate_confidence(self, response: Dict[str, Any]) -> float:
        """
        估算 OCR 置信度
        
        参数:
        - response: OCR 响应
        
        返回:
        - 置信度（0-1）
        """
        # DeepSeek OCR 不直接提供置信度，我们基于响应质量估算
        try:
            # 检查是否有完成原因
            if "choices" in response and len(response["choices"]) > 0:
                choice = response["choices"][0]
                finish_reason = choice.get("finish_reason", "")
                
                # 如果正常完成，置信度较高
                if finish_reason == "stop":
                    return 0.95
                elif finish_reason == "length":
                    # 达到长度限制，可能被截断
                    return 0.85
                else:
                    return 0.80
            
            return 0.75
        except Exception:
            return 0.70
    
    async def health_check(self) -> bool:
        """
        检查 OCR 服务健康状态
        
        返回:
        - 是否健康
        """
        try:
            response = await self.client.get(f"{self.base_url}/models")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"OCR health check failed: {e}")
            return False


# 全局 OCR 客户端实例
_ocr_client: Optional[DeepSeekOCRClient] = None


def get_ocr_client() -> DeepSeekOCRClient:
    """获取全局 OCR 客户端实例（从环境变量加载配置）"""
    global _ocr_client
    if _ocr_client is None:
        ocr_url = os.getenv("DEEPSEEK_OCR_URL", "https://api.siliconflow.cn/v1")
        api_key = os.getenv("DEEPSEEK_OCR_API_KEY")
        model = os.getenv("DEEPSEEK_OCR_MODEL", "deepseek-ai/DeepSeek-OCR")
        
        # 根据是否有 API key 调整超时时间
        # 云服务增加超时时间到120秒，应对复杂图片的OCR处理
        timeout = 120 if api_key else 600
        
        _ocr_client = DeepSeekOCRClient(
            base_url=ocr_url,
            api_key=api_key,
            model=model,
            timeout=timeout
        )
    return _ocr_client


async def close_ocr_client():
    """关闭全局 OCR 客户端"""
    global _ocr_client
    if _ocr_client is not None:
        await _ocr_client.close()
        _ocr_client = None
