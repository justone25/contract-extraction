"""
企业信息模拟服务
提供企业工商信息、营业执照等数据的模拟
"""
import logging
from typing import Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================

class EnterpriseInfo(BaseModel):
    """企业信息"""
    enterprise_name: str = Field(description="企业名称")
    credit_code: str = Field(description="统一社会信用代码")
    legal_representative: str = Field(description="法定代表人")
    registered_capital: str = Field(description="注册资本")
    establishment_date: datetime = Field(description="成立日期")
    business_term: str = Field(description="营业期限")
    registration_authority: str = Field(description="登记机关")
    business_scope: str = Field(description="经营范围")
    address: str = Field(description="注册地址")
    business_status: str = Field(description="经营状态")
    enterprise_type: str = Field(description="企业类型")
    
    # 营业执照信息
    license_number: str = Field(description="营业执照注册号")
    license_issue_date: datetime = Field(description="营业执照发证日期")
    
    # 公章信息
    official_seal_name: str = Field(description="公章名称")
    seal_registration_number: Optional[str] = Field(default=None, description="印章备案号")


class ShareholderInfo(BaseModel):
    """股东信息"""
    shareholder_name: str = Field(description="股东名称")
    shareholder_type: str = Field(description="股东类型：自然人/企业")
    investment_amount: str = Field(description="认缴出资额")
    investment_ratio: str = Field(description="持股比例")


class EnterpriseDetailInfo(BaseModel):
    """企业详细信息"""
    basic_info: EnterpriseInfo
    shareholders: List[ShareholderInfo]


# ==================== 模拟数据存储 ====================

class EnterpriseInfoMockService:
    """企业信息模拟服务"""
    
    def __init__(self):
        """初始化服务"""
        self._data_by_name: Dict[str, EnterpriseDetailInfo] = {}
        self._data_by_code: Dict[str, EnterpriseDetailInfo] = {}
        self._load_mock_data()
        logger.info("Initialized EnterpriseInfoMockService")
    
    def _load_mock_data(self):
        """加载模拟数据"""
        # 模拟数据 1: 某某科技有限公司
        enterprise1 = EnterpriseDetailInfo(
            basic_info=EnterpriseInfo(
                enterprise_name="某某科技有限公司",
                credit_code="91110000MA001234XX",
                legal_representative="李四",
                registered_capital="1000万元人民币",
                establishment_date=datetime(2020, 1, 15),
                business_term="2020-01-15至无固定期限",
                registration_authority="北京市市场监督管理局",
                business_scope="技术开发、技术咨询、技术服务；软件开发；计算机系统服务",
                address="北京市海淀区中关村大街1号",
                business_status="在营（开业）",
                enterprise_type="有限责任公司",
                license_number="110000001234567",
                license_issue_date=datetime(2020, 1, 15),
                official_seal_name="某某科技有限公司",
                seal_registration_number="京公章备字[2020]001234号"
            ),
            shareholders=[
                ShareholderInfo(
                    shareholder_name="李四",
                    shareholder_type="自然人",
                    investment_amount="600万元",
                    investment_ratio="60%"
                ),
                ShareholderInfo(
                    shareholder_name="王五",
                    shareholder_type="自然人",
                    investment_amount="400万元",
                    investment_ratio="40%"
                )
            ]
        )
        
        # 模拟数据 2: 某某公司（担保人）
        enterprise2 = EnterpriseDetailInfo(
            basic_info=EnterpriseInfo(
                enterprise_name="某某公司",
                credit_code="91110000MA005678YY",
                legal_representative="赵六",
                registered_capital="5000万元人民币",
                establishment_date=datetime(2018, 6, 20),
                business_term="2018-06-20至2048-06-19",
                registration_authority="北京市市场监督管理局",
                business_scope="企业管理咨询；投资管理；资产管理",
                address="北京市朝阳区建国路88号",
                business_status="在营（开业）",
                enterprise_type="有限责任公司",
                license_number="110000005678901",
                license_issue_date=datetime(2018, 6, 20),
                official_seal_name="某某公司",
                seal_registration_number="京公章备字[2018]005678号"
            ),
            shareholders=[
                ShareholderInfo(
                    shareholder_name="赵六",
                    shareholder_type="自然人",
                    investment_amount="3000万元",
                    investment_ratio="60%"
                ),
                ShareholderInfo(
                    shareholder_name="某某投资公司",
                    shareholder_type="企业",
                    investment_amount="2000万元",
                    investment_ratio="40%"
                )
            ]
        )
        
        # 模拟数据 3: 测试企业
        enterprise3 = EnterpriseDetailInfo(
            basic_info=EnterpriseInfo(
                enterprise_name="测试企业",
                credit_code="91110000MA999999XX",
                legal_representative="测试法人",
                registered_capital="1000万元人民币",
                establishment_date=datetime(2024, 1, 1),
                business_term="2024-01-01至无固定期限",
                registration_authority="北京市市场监督管理局",
                business_scope="技术开发、技术服务",
                address="北京市海淀区测试路1号",
                business_status="在营（开业）",
                enterprise_type="有限责任公司",
                license_number="110000999999999",
                license_issue_date=datetime(2024, 1, 1),
                official_seal_name="测试企业",
                seal_registration_number="京公章备字[2024]999999号"
            ),
            shareholders=[
                ShareholderInfo(
                    shareholder_name="测试股东",
                    shareholder_type="自然人",
                    investment_amount="1000万元",
                    investment_ratio="100%"
                )
            ]
        )
        
        # 存储数据（按名称和信用代码索引）
        for enterprise in [enterprise1, enterprise2, enterprise3]:
            name = enterprise.basic_info.enterprise_name
            code = enterprise.basic_info.credit_code
            self._data_by_name[name] = enterprise
            self._data_by_code[code] = enterprise
        
        logger.info(f"Loaded {len(self._data_by_name)} mock enterprise records")
    
    def get_by_name(self, enterprise_name: str) -> Optional[EnterpriseDetailInfo]:
        """根据企业名称查询"""
        info = self._data_by_name.get(enterprise_name)
        if info:
            logger.info(f"Retrieved enterprise info for name: {enterprise_name}")
            return info
        logger.warning(f"No enterprise info found for name: {enterprise_name}")
        return None
    
    def get_by_credit_code(self, credit_code: str) -> Optional[EnterpriseDetailInfo]:
        """根据统一社会信用代码查询"""
        info = self._data_by_code.get(credit_code)
        if info:
            logger.info(f"Retrieved enterprise info for credit_code: {credit_code}")
            return info
        logger.warning(f"No enterprise info found for credit_code: {credit_code}")
        return None
    
    def verify_legal_representative(self, enterprise_name: str, legal_rep: str) -> bool:
        """验证法定代表人"""
        info = self.get_by_name(enterprise_name)
        if info:
            is_valid = info.basic_info.legal_representative == legal_rep
            logger.info(f"Legal representative verification for {enterprise_name}: {is_valid}")
            return is_valid
        return False
    
    def verify_credit_code(self, enterprise_name: str, credit_code: str) -> bool:
        """验证统一社会信用代码"""
        info = self.get_by_name(enterprise_name)
        if info:
            is_valid = info.basic_info.credit_code == credit_code
            logger.info(f"Credit code verification for {enterprise_name}: {is_valid}")
            return is_valid
        return False
    
    def verify_official_seal(self, enterprise_name: str, seal_name: str) -> bool:
        """验证公章名称"""
        info = self.get_by_name(enterprise_name)
        if info:
            is_valid = info.basic_info.official_seal_name == seal_name
            logger.info(f"Official seal verification for {enterprise_name}: {is_valid}")
            return is_valid
        return False
    
    def add_mock_data(self, enterprise: EnterpriseDetailInfo):
        """添加模拟数据（用于测试）"""
        name = enterprise.basic_info.enterprise_name
        code = enterprise.basic_info.credit_code
        self._data_by_name[name] = enterprise
        self._data_by_code[code] = enterprise
        logger.info(f"Added mock enterprise data: {name}")
    
    def list_enterprises(self) -> List[str]:
        """列出所有企业名称"""
        return list(self._data_by_name.keys())


# 全局服务实例
_service: Optional[EnterpriseInfoMockService] = None


def get_enterprise_info_service() -> EnterpriseInfoMockService:
    """获取全局服务实例"""
    global _service
    if _service is None:
        _service = EnterpriseInfoMockService()
    return _service
