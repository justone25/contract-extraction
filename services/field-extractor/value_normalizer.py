"""
数值标准化模块
将提取的原始文本转换为标准化格式
"""
import re
import logging
from typing import Any, Optional, Tuple
from datetime import datetime
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)


class ValueNormalizer:
    """数值标准化器"""
    
    # 中文数字映射
    CHINESE_NUMBERS = {
        '零': 0, '一': 1, '二': 2, '三': 3, '四': 4,
        '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
        '壹': 1, '贰': 2, '叁': 3, '肆': 4, '伍': 5,
        '陆': 6, '柒': 7, '捌': 8, '玖': 9,
        '十': 10, '拾': 10, '百': 100, '佰': 100,
        '千': 1000, '仟': 1000, '万': 10000, '萬': 10000,
        '亿': 100000000, '億': 100000000
    }
    
    # 单位映射（金额）
    AMOUNT_UNITS = {
        '元': 1,
        '万元': 10000,
        '萬元': 10000,
        '亿元': 100000000,
        '億元': 100000000,
        '千元': 1000,
        '仟元': 1000,
        '百元': 100,
        '佰元': 100,
    }
    
    def normalize_amount(self, raw_text: str) -> Tuple[Optional[Decimal], str]:
        """
        标准化金额
        
        参数:
        - raw_text: 原始文本（如 "壹佰万元", "1,000,000.00", "100万元"）
        
        返回:
        - (标准化值, 错误信息)
        """
        try:
            if not raw_text:
                return None, "Empty input"
            
            raw_text = raw_text.strip()
            
            # 1. 尝试解析纯数字（带逗号和小数点）
            # 如: "1,000,000.00", "1000000"
            cleaned = raw_text.replace(',', '').replace('，', '')
            
            # 提取数字部分
            number_match = re.search(r'([\d.]+)', cleaned)
            if number_match:
                number_str = number_match.group(1)
                try:
                    base_value = Decimal(number_str)
                    
                    # 检查单位（必须在数字之后）
                    unit_multiplier = self._extract_unit_multiplier(raw_text, number_str)
                    final_value = base_value * unit_multiplier
                    
                    return final_value, None
                except InvalidOperation:
                    pass
            
            # 2. 尝试解析中文金额
            # 如: "壹佰万元", "一千万元"
            chinese_value = self._parse_chinese_amount(raw_text)
            if chinese_value is not None:
                return Decimal(str(chinese_value)), None
            
            # 3. 无法解析
            return None, f"Cannot parse amount: {raw_text}"
            
        except Exception as e:
            logger.error(f"Error normalizing amount '{raw_text}': {e}", exc_info=True)
            return None, str(e)
    
    def _extract_unit_multiplier(self, text: str, number_str: str = None) -> Decimal:
        """提取单位乘数"""
        # 如果提供了数字字符串，确保单位在数字之后
        if number_str:
            number_pos = text.find(number_str)
            if number_pos != -1:
                after_number = text[number_pos + len(number_str):]
                # 按长度排序，优先匹配长单位（如"万元"而不是"元"）
                sorted_units = sorted(self.AMOUNT_UNITS.items(), key=lambda x: len(x[0]), reverse=True)
                for unit, multiplier in sorted_units:
                    if unit in after_number:
                        return Decimal(str(multiplier))
        else:
            # 没有数字位置信息，直接匹配
            sorted_units = sorted(self.AMOUNT_UNITS.items(), key=lambda x: len(x[0]), reverse=True)
            for unit, multiplier in sorted_units:
                if unit in text:
                    return Decimal(str(multiplier))
        
        return Decimal('1')
    
    def _parse_chinese_amount(self, text: str) -> Optional[float]:
        """
        解析中文金额
        
        示例:
        - "壹佰万元" -> 1000000
        - "一千万元" -> 10000000
        - "五十万元" -> 500000
        """
        try:
            # 移除"元"、"整"等后缀
            text = text.replace('元', '').replace('整', '').strip()
            
            # 检查是否包含中文数字
            has_chinese = any(char in self.CHINESE_NUMBERS for char in text)
            if not has_chinese:
                return None
            
            result = 0
            current = 0
            unit = 1
            
            i = 0
            while i < len(text):
                char = text[i]
                
                if char in self.CHINESE_NUMBERS:
                    num = self.CHINESE_NUMBERS[char]
                    
                    # 如果是单位（十、百、千、万、亿）
                    if num >= 10:
                        if num == 10 or num == 100 or num == 1000:
                            # 十、百、千
                            if current == 0:
                                current = 1
                            current *= num
                        elif num == 10000:
                            # 万
                            if current == 0:
                                current = 1
                            result += current * num
                            current = 0
                        elif num == 100000000:
                            # 亿
                            if current == 0:
                                current = 1
                            result += current * num
                            current = 0
                    else:
                        # 数字 0-9
                        current = current * 10 + num
                
                i += 1
            
            result += current
            return float(result)
            
        except Exception as e:
            logger.warning(f"Error parsing Chinese amount '{text}': {e}")
            return None
    
    def normalize_date(self, raw_text: str) -> Tuple[Optional[str], str]:
        """
        标准化日期为 ISO 8601 格式 (YYYY-MM-DD)
        
        参数:
        - raw_text: 原始文本（如 "2024年1月1日", "2024-01-01"）
        
        返回:
        - (标准化值, 错误信息)
        """
        try:
            if not raw_text:
                return None, "Empty input"
            
            raw_text = raw_text.strip()
            
            # 1. 已经是 ISO 格式
            if re.match(r'^\d{4}-\d{2}-\d{2}$', raw_text):
                return raw_text, None
            
            # 2. 中文格式: "2024年1月1日"
            match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', raw_text)
            if match:
                year, month, day = match.groups()
                date_str = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                
                # 验证日期有效性
                try:
                    datetime.strptime(date_str, '%Y-%m-%d')
                    return date_str, None
                except ValueError as e:
                    return None, f"Invalid date: {e}"
            
            # 3. 斜杠格式: "2024/1/1"
            match = re.search(r'(\d{4})/(\d{1,2})/(\d{1,2})', raw_text)
            if match:
                year, month, day = match.groups()
                date_str = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                
                try:
                    datetime.strptime(date_str, '%Y-%m-%d')
                    return date_str, None
                except ValueError as e:
                    return None, f"Invalid date: {e}"
            
            # 4. 点格式: "2024.1.1"
            match = re.search(r'(\d{4})\.(\d{1,2})\.(\d{1,2})', raw_text)
            if match:
                year, month, day = match.groups()
                date_str = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                
                try:
                    datetime.strptime(date_str, '%Y-%m-%d')
                    return date_str, None
                except ValueError as e:
                    return None, f"Invalid date: {e}"
            
            return None, f"Cannot parse date: {raw_text}"
            
        except Exception as e:
            logger.error(f"Error normalizing date '{raw_text}': {e}", exc_info=True)
            return None, str(e)
    
    def normalize_rate(self, raw_text: str) -> Tuple[Optional[Decimal], str]:
        """
        标准化利率（百分号转小数）
        
        参数:
        - raw_text: 原始文本（如 "5.5%", "5.5"）
        
        返回:
        - (标准化值, 错误信息) - 返回小数形式，如 0.055
        """
        try:
            if not raw_text:
                return None, "Empty input"
            
            raw_text = raw_text.strip()
            
            # 移除百分号
            text = raw_text.replace('%', '').replace('％', '').strip()
            
            # 提取数字
            match = re.search(r'([\d.]+)', text)
            if match:
                number_str = match.group(1)
                try:
                    rate_value = Decimal(number_str)
                    
                    # 如果原文有百分号，转换为小数
                    if '%' in raw_text or '％' in raw_text:
                        rate_value = rate_value / 100
                    
                    return rate_value, None
                except InvalidOperation:
                    return None, f"Invalid number: {number_str}"
            
            return None, f"Cannot parse rate: {raw_text}"
            
        except Exception as e:
            logger.error(f"Error normalizing rate '{raw_text}': {e}", exc_info=True)
            return None, str(e)
    
    def normalize_term(self, raw_text: str) -> Tuple[Optional[int], str]:
        """
        标准化期限（统一为月数）
        
        参数:
        - raw_text: 原始文本（如 "12个月", "1年", "24"）
        
        返回:
        - (标准化值（月数）, 错误信息)
        """
        try:
            if not raw_text:
                return None, "Empty input"
            
            raw_text = raw_text.strip()
            
            # 提取数字
            match = re.search(r'(\d+)', raw_text)
            if not match:
                return None, f"No number found in: {raw_text}"
            
            number = int(match.group(1))
            
            # 检查单位
            if '年' in raw_text:
                # 年转月
                return number * 12, None
            elif '月' in raw_text or '个月' in raw_text:
                # 已经是月
                return number, None
            elif '天' in raw_text or '日' in raw_text:
                # 天转月（按30天一个月）
                return number // 30, None
            else:
                # 默认为月
                return number, None
            
        except Exception as e:
            logger.error(f"Error normalizing term '{raw_text}': {e}", exc_info=True)
            return None, str(e)
    
    def normalize_value(
        self,
        raw_text: str,
        field_type: str
    ) -> Tuple[Optional[Any], str]:
        """
        根据字段类型标准化值
        
        参数:
        - raw_text: 原始文本
        - field_type: 字段类型 (amount, date, rate, term, string, number)
        
        返回:
        - (标准化值, 错误信息)
        """
        if field_type == 'amount':
            return self.normalize_amount(raw_text)
        elif field_type == 'date':
            return self.normalize_date(raw_text)
        elif field_type == 'rate':
            return self.normalize_rate(raw_text)
        elif field_type == 'term':
            return self.normalize_term(raw_text)
        elif field_type == 'number':
            try:
                # 移除逗号
                cleaned = raw_text.replace(',', '').replace('，', '')
                match = re.search(r'([\d.]+)', cleaned)
                if match:
                    return Decimal(match.group(1)), None
                return None, f"Cannot parse number: {raw_text}"
            except Exception as e:
                return None, str(e)
        elif field_type == 'string':
            # 字符串不需要标准化，只清理空白
            return raw_text.strip(), None
        else:
            return raw_text, f"Unknown field type: {field_type}"
    
    def format_amount(self, amount: Decimal, with_unit: bool = True) -> str:
        """
        格式化金额为可读形式
        
        参数:
        - amount: 金额（Decimal）
        - with_unit: 是否包含单位
        
        返回:
        - 格式化字符串（如 "1,000,000.00元"）
        """
        try:
            # 格式化为带逗号的字符串
            formatted = f"{amount:,.2f}"
            
            if with_unit:
                formatted += "元"
            
            return formatted
        except Exception as e:
            logger.error(f"Error formatting amount {amount}: {e}")
            return str(amount)
    
    def format_rate(self, rate: Decimal, as_percentage: bool = True) -> str:
        """
        格式化利率
        
        参数:
        - rate: 利率（小数形式，如 0.055）
        - as_percentage: 是否转换为百分比形式
        
        返回:
        - 格式化字符串（如 "5.50%"）
        """
        try:
            if as_percentage:
                percentage = rate * 100
                return f"{percentage:.2f}%"
            else:
                return f"{rate:.4f}"
        except Exception as e:
            logger.error(f"Error formatting rate {rate}: {e}")
            return str(rate)


# 全局标准化器实例
_normalizer: Optional[ValueNormalizer] = None


def get_normalizer() -> ValueNormalizer:
    """获取全局标准化器实例"""
    global _normalizer
    if _normalizer is None:
        _normalizer = ValueNormalizer()
    return _normalizer
