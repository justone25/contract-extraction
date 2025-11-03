"""
Markdown 转换器 - 将各种文档内容转换为适合 LLM 阅读的 Markdown 格式
"""
import re
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


class MarkdownConverter:
    """Markdown 转换器"""

    def __init__(self):
        """初始化转换器"""
        self.contract_keywords = [
            '合同', '协议', '条款', '甲方', '乙方', '借款', '贷款', '利率', '期限',
            '担保', '抵押', '质押', '违约', '责任', '权利', '义务', '金额', '日期',
            '签字', '盖章', '生效', '终止', '争议', '解决', '法院', '仲裁'
        ]

    def convert_to_markdown(self, text: str, document_type: str = "contract") -> str:
        """
        将纯文本转换为结构化的 Markdown 格式

        参数:
        - text: 原始文本
        - document_type: 文档类型

        返回:
        - Markdown 格式的文本
        """
        try:
            # 1. 清理文本
            cleaned_text = self._clean_text(text)

            # 2. 识别文档结构
            structure = self._identify_structure(cleaned_text)

            # 3. 转换为 Markdown
            markdown = self._convert_to_markdown(cleaned_text, structure, document_type)

            logger.info(f"Converted {len(text)} chars to {len(markdown)} chars Markdown")
            return markdown

        except Exception as e:
            logger.error(f"Markdown conversion failed: {e}", exc_info=True)
            # 如果转换失败，返回清理后的基础文本
            return self._clean_text(text)

    def _clean_text(self, text: str) -> str:
        """
        清理和标准化文本

        参数:
        - text: 原始文本

        返回:
        - 清理后的文本
        """
        # 移除多余的空白字符
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # 最多保留两个连续换行
        text = re.sub(r'[ \t]+', ' ', text)  # 合并多个空格/制表符

        # 修复常见的 OCR 错误
        text = text.replace(' ，', '，')  # 修复逗号前的空格
        text = text.replace(' 。', '。')  # 修复句号前的空格
        text = text.replace(' ：', '：')  # 修复冒号前的空格

        # 移除页眉页脚（简单启发式）
        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            line = line.strip()
            # 跳过可能的页码
            if re.match(r'^\d+$', line) and len(line) <= 3:
                continue
            # 跳过过短的行（可能是页眉页脚）
            if len(line) < 5:
                continue
            cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    def _identify_structure(self, text: str) -> Dict[str, List[int]]:
        """
        识别文档结构

        参数:
        - text: 文本内容

        返回:
        - 结构信息字典
        """
        structure = {
            'titles': [],
            'articles': [],
            'sections': [],
            'amounts': [],
            'dates': [],
            'parties': []
        }

        lines = text.split('\n')

        for i, line in enumerate(lines):
            line = line.strip()

            # 识别标题（通常包含"第X章"、"第X条"等）
            if re.match(r'^第[一二三四五六七八九十\d]+[章节条款]', line):
                structure['titles'].append(i)

            # 识别条款（如"1."、"第一条"等）
            elif re.match(r'^\d+[\.、]', line) or re.match(r'^第[一二三四五六七八九十\d]+条', line):
                structure['articles'].append(i)

            # 识别金额
            elif re.search(r'[\d,，.]+\s*[万千百十]?元', line):
                structure['amounts'].append(i)

            # 识别日期
            elif re.search(r'\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2}', line):
                structure['dates'].append(i)

            # 识别当事人
            elif any(keyword in line for keyword in ['甲方', '乙方', '借款人', '贷款人', '担保人']):
                structure['parties'].append(i)

        return structure

    def _convert_to_markdown(self, text: str, structure: Dict[str, List[int]], document_type: str) -> str:
        """
        根据识别的结构转换为 Markdown

        参数:
        - text: 清理后的文本
        - structure: 文档结构
        - document_type: 文档类型

        返回:
        - Markdown 格式文本
        """
        lines = text.split('\n')
        markdown_lines = []

        # 添加文档标题
        if document_type == "contract":
            markdown_lines.append("# 📄 合同文档")
        else:
            markdown_lines.append(f"# 📄 {document_type}文档")

        markdown_lines.append("")  # 空行
        markdown_lines.append("---")
        markdown_lines.append("")  # 空行

        i = 0
        n = len(lines)

        while i < n:
            line = lines[i].strip()

            # 跳过空行
            if not line:
                i += 1
                continue

            # 处理标题
            if i in structure['titles']:
                if re.match(r'^第[一二三四五六七八九十\d]+章', line):
                    markdown_lines.append(f"## {line}")
                else:
                    markdown_lines.append(f"### {line}")
                markdown_lines.append("")

            # 处理条款
            elif i in structure['articles']:
                markdown_lines.append(f"**{line}**")
                if i + 1 < n and lines[i + 1].strip():
                    markdown_lines.append("")

            # 处理金额（添加高亮）
            elif i in structure['amounts']:
                amount = re.sub(r'([\d,，.]+\s*[万千百十]?元)', r'**\1**', line)
                markdown_lines.append(f"💰 {amount}")

            # 处理日期（添加图标）
            elif i in structure['dates']:
                markdown_lines.append(f"📅 {line}")

            # 处理当事人信息
            elif i in structure['parties']:
                markdown_lines.append(f"👤 {line}")

            # 普通段落
            else:
                # 检查是否是列表项
                if re.match(r'^[（\(]\d+[）\)]', line) or re.match(r'^[•·▪▫]', line):
                    markdown_lines.append(f"- {line}")
                else:
                    markdown_lines.append(line)

            i += 1

        # 添加文档信息摘要
        markdown_lines.append("")
        markdown_lines.append("---")
        markdown_lines.append("")
        markdown_lines.append("## 📋 文档信息摘要")
        markdown_lines.append("")

        # 统计关键信息
        if structure['parties']:
            markdown_lines.append(f"**当事人数量**: {len(set(structure['parties']))}")

        if structure['amounts']:
            markdown_lines.append(f"**金额提及次数**: {len(set(structure['amounts']))}")

        if structure['dates']:
            markdown_lines.append(f"**日期提及次数**: {len(set(structure['dates']))}")

        if structure['articles']:
            markdown_lines.append(f"**条款数量**: {len(set(structure['articles']))}")

        markdown_lines.append("")
        markdown_lines.append("---")
        markdown_lines.append("")
        markdown_lines.append("*本文档由 AI 自动转换，请重要信息时核对原文*")

        return '\n'.join(markdown_lines)

    def extract_key_info(self, text: str) -> Dict[str, Any]:
        """
        提取文档关键信息

        参数:
        - text: 文档文本

        返回:
        - 关键信息字典
        """
        key_info = {
            'parties': [],
            'amounts': [],
            'dates': [],
            'contract_type': 'unknown',
            'key_terms': []
        }

        lines = text.split('\n')

        for line in lines:
            line = line.strip()

            # 提取当事人
            if '甲方' in line:
                party_match = re.search(r'甲方[：:]\s*([^。\n]+)', line)
                if party_match:
                    key_info['parties'].append(('甲方', party_match.group(1).strip()))

            if '乙方' in line:
                party_match = re.search(r'乙方[：:]\s*([^。\n]+)', line)
                if party_match:
                    key_info['parties'].append(('乙方', party_match.group(1).strip()))

            # 提取金额
            amount_matches = re.findall(r'[\d,，.]+\s*[万千百十]?元', line)
            for amount in amount_matches:
                key_info['amounts'].append(amount)

            # 提取日期
            date_matches = re.findall(r'\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2}', line)
            key_info['dates'].extend(date_matches)

        return key_info