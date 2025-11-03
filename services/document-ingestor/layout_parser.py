"""
版式解析模块
实现章节结构识别、标题提取、段落分析
"""
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Section:
    """章节数据结构"""
    level: int  # 章节层级 (1=一级标题, 2=二级标题, etc.)
    number: str  # 章节编号 (如 "第一条", "1.1", "（一）")
    title: str  # 章节标题
    content: str  # 章节内容
    start_pos: int  # 在原文中的起始位置
    end_pos: int  # 在原文中的结束位置
    parent_number: Optional[str] = None  # 父章节编号


class LayoutParser:
    """版式解析器"""
    
    # 章节编号模式
    SECTION_PATTERNS = [
        # 第X条/章/节
        (r'^第[一二三四五六七八九十百千]+[条章节][\s　]*(.+?)$', 1),
        # 数字编号: 1. 或 1、
        (r'^(\d+)[\.、][\s　]*(.+?)$', 2),
        # 数字编号: 1.1 或 1.1.1
        (r'^(\d+(?:\.\d+)+)[\.、]?[\s　]*(.+?)$', 2),
        # 中文编号: （一）、（二）
        (r'^[（(][一二三四五六七八九十]+[）)][\s　]*(.+?)$', 3),
        # 英文编号: (a)、(b)
        (r'^[（(][a-zA-Z]+[）)][\s　]*(.+?)$', 4),
    ]
    
    # 合同类型关键词
    CONTRACT_TYPE_KEYWORDS = {
        'loan_contract': ['借款合同', '贷款合同', '流动资金借款', '固定资产贷款'],
        'guarantee_contract': ['保证合同', '担保合同', '保证书'],
        'mortgage_contract': ['抵押合同', '抵押担保', '不动产抵押'],
        'pledge_contract': ['质押合同', '质押担保', '动产质押', '权利质押'],
        'financing_contract': ['融资合同', '最高额融资', '综合授信'],
        'loan_voucher': ['借款凭证', '借据', '借款借据'],
        'withdrawal_application': ['提款申请', '提款申请书', '用款申请'],
        'resolution': ['决议', '股东会决议', '董事会决议'],
        'credit_approval': ['授信批复', '贷款批复', '信贷批复'],
    }
    
    def __init__(self):
        """初始化解析器"""
        self.sections: List[Section] = []
        self.section_map: Dict[str, Section] = {}
    
    def parse(self, text: str) -> List[Section]:
        """
        解析文本，提取章节结构
        
        参数:
        - text: OCR 识别的文本
        
        返回:
        - 章节列表
        """
        self.sections = []
        self.section_map = {}
        
        # 按行分割
        lines = text.split('\n')
        
        current_section = None
        content_buffer = []
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            
            # 尝试匹配章节标题
            section_info = self._match_section(line)
            
            if section_info:
                # 保存上一个章节
                if current_section:
                    current_section.content = '\n'.join(content_buffer).strip()
                    current_section.end_pos = i
                    self.sections.append(current_section)
                    self.section_map[current_section.number] = current_section
                
                # 创建新章节
                level, number, title = section_info
                current_section = Section(
                    level=level,
                    number=number,
                    title=title,
                    content='',
                    start_pos=i,
                    end_pos=i
                )
                content_buffer = []
            else:
                # 累积章节内容
                if current_section:
                    content_buffer.append(line)
        
        # 保存最后一个章节
        if current_section:
            current_section.content = '\n'.join(content_buffer).strip()
            current_section.end_pos = len(lines)
            self.sections.append(current_section)
            self.section_map[current_section.number] = current_section
        
        # 建立父子关系
        self._build_hierarchy()
        
        logger.info(f"Parsed {len(self.sections)} sections")
        return self.sections
    
    def _match_section(self, line: str) -> Optional[Tuple[int, str, str]]:
        """
        匹配章节标题
        
        返回:
        - (level, number, title) 或 None
        """
        for pattern, level in self.SECTION_PATTERNS:
            match = re.match(pattern, line)
            if match:
                if level == 1:
                    # 第X条格式
                    number = line.split()[0]  # "第一条"
                    title = match.group(1).strip()
                    return (level, number, title)
                elif level in [2, 3, 4]:
                    # 数字或中文编号
                    number = match.group(1).strip()
                    title = match.group(2).strip() if match.lastindex >= 2 else ''
                    return (level, number, title)
        
        return None
    
    def _build_hierarchy(self):
        """建立章节父子关系"""
        parent_stack = []
        
        for section in self.sections:
            # 弹出比当前层级高或相等的父节点
            while parent_stack and parent_stack[-1].level >= section.level:
                parent_stack.pop()
            
            # 设置父节点
            if parent_stack:
                section.parent_number = parent_stack[-1].number
            
            # 当前节点入栈
            parent_stack.append(section)
    
    def get_section_by_number(self, number: str) -> Optional[Section]:
        """根据编号获取章节"""
        return self.section_map.get(number)
    
    def find_sections_by_keyword(self, keyword: str) -> List[Section]:
        """
        根据关键词查找章节
        
        参数:
        - keyword: 关键词
        
        返回:
        - 匹配的章节列表
        """
        results = []
        for section in self.sections:
            if keyword in section.title or keyword in section.content:
                results.append(section)
        return results
    
    def get_section_tree(self) -> Dict[str, Any]:
        """
        获取章节树结构
        
        返回:
        - 树形结构的字典
        """
        tree = []
        section_dict = {s.number: s for s in self.sections}
        
        for section in self.sections:
            if not section.parent_number:
                # 顶级章节
                tree.append(self._build_section_node(section, section_dict))
        
        return {'sections': tree}
    
    def _build_section_node(self, section: Section, section_dict: Dict[str, Section]) -> Dict[str, Any]:
        """构建章节节点"""
        node = {
            'number': section.number,
            'title': section.title,
            'level': section.level,
            'content_preview': section.content[:100] if section.content else '',
            'children': []
        }
        
        # 查找子章节
        for s in self.sections:
            if s.parent_number == section.number:
                node['children'].append(self._build_section_node(s, section_dict))
        
        return node
    
    def identify_contract_type(self, text: str, filename: str = '') -> str:
        """
        识别合同类型
        
        参数:
        - text: 合同文本
        - filename: 文件名（可选）
        
        返回:
        - 合同类型代码
        """
        # 首先从文件名判断
        if filename:
            filename_lower = filename.lower()
            for contract_type, keywords in self.CONTRACT_TYPE_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in filename:
                        logger.info(f"Contract type identified from filename: {contract_type}")
                        return contract_type
        
        # 从文本内容判断
        # 统计每种类型的关键词出现次数
        type_scores = {}
        text_lower = text[:1000]  # 只检查前1000字符
        
        for contract_type, keywords in self.CONTRACT_TYPE_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                count = text_lower.count(keyword)
                score += count * 10  # 每个关键词出现一次得10分
            
            if score > 0:
                type_scores[contract_type] = score
        
        # 返回得分最高的类型
        if type_scores:
            best_type = max(type_scores.items(), key=lambda x: x[1])
            logger.info(f"Contract type identified: {best_type[0]} (score: {best_type[1]})")
            return best_type[0]
        
        logger.warning("Could not identify contract type, returning 'unknown'")
        return 'unknown'
    
    def extract_key_sections(self, text: str) -> Dict[str, str]:
        """
        提取关键章节
        
        参数:
        - text: 合同文本
        
        返回:
        - 关键章节字典 {章节名: 内容}
        """
        # 解析章节
        sections = self.parse(text)
        
        # 定义关键章节关键词
        key_section_keywords = {
            '贷款金额': ['贷款金额', '借款金额', '融资金额', '授信额度'],
            '贷款期限': ['贷款期限', '借款期限', '融资期限', '到期日'],
            '贷款利率': ['贷款利率', '借款利率', '利率', '年利率'],
            '还款方式': ['还款方式', '还款计划', '偿还方式'],
            '担保方式': ['担保方式', '担保', '保证', '抵押', '质押'],
            '合同编号': ['合同编号', '合同号', '编号'],
            '借款人': ['借款人', '甲方', '贷款人'],
            '贷款人': ['贷款人', '乙方', '出借人'],
        }
        
        key_sections = {}
        
        for section_name, keywords in key_section_keywords.items():
            for section in sections:
                # 检查标题或内容是否包含关键词
                for keyword in keywords:
                    if keyword in section.title or keyword in section.content[:50]:
                        key_sections[section_name] = section.content
                        break
                if section_name in key_sections:
                    break
        
        return key_sections
    
    def generate_section_map(self) -> Dict[str, Any]:
        """
        生成章节映射表
        
        返回:
        - 章节映射表，包含章节编号、标题、位置等信息
        """
        section_map = []
        
        for section in self.sections:
            section_map.append({
                'number': section.number,
                'title': section.title,
                'level': section.level,
                'start_pos': section.start_pos,
                'end_pos': section.end_pos,
                'parent_number': section.parent_number,
                'content_length': len(section.content),
                'has_children': any(s.parent_number == section.number for s in self.sections)
            })
        
        return {
            'total_sections': len(self.sections),
            'sections': section_map
        }


def parse_contract_layout(text: str, filename: str = '') -> Dict[str, Any]:
    """
    解析合同版式（便捷函数）
    
    参数:
    - text: 合同文本
    - filename: 文件名
    
    返回:
    - 解析结果字典
    """
    parser = LayoutParser()
    
    # 识别合同类型
    contract_type = parser.identify_contract_type(text, filename)
    
    # 解析章节
    sections = parser.parse(text)
    
    # 提取关键章节
    key_sections = parser.extract_key_sections(text)
    
    # 生成章节映射表
    section_map = parser.generate_section_map()
    
    return {
        'contract_type': contract_type,
        'total_sections': len(sections),
        'sections': [
            {
                'number': s.number,
                'title': s.title,
                'level': s.level,
                'content_preview': s.content[:100] if s.content else ''
            }
            for s in sections
        ],
        'key_sections': key_sections,
        'section_map': section_map
    }
