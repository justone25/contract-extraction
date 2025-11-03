"""
信贷系统模拟服务
提供贷款额度、还款计划、合同登记、定价等信息的模拟数据
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================

class LoanQuota(BaseModel):
    """贷款额度信息"""
    business_id: str = Field(description="业务编号")
    customer_name: str = Field(description="客户名称")
    credit_code: Optional[str] = Field(default=None, description="统一社会信用代码")
    quota_amount: Decimal = Field(description="授信额度")
    used_amount: Decimal = Field(description="已用额度")
    available_amount: Decimal = Field(description="可用额度")
    quota_start_date: datetime = Field(description="额度起始日期")
    quota_end_date: datetime = Field(description="额度到期日期")
    currency: str = Field(default="CNY", description="币种")


class RepaymentPlan(BaseModel):
    """还款计划"""
    business_id: str = Field(description="业务编号")
    period_number: int = Field(description="期数")
    repayment_date: datetime = Field(description="还款日期")
    principal_amount: Decimal = Field(description="本金金额")
    interest_amount: Decimal = Field(description="利息金额")
    total_amount: Decimal = Field(description="总金额")
    repayment_method: str = Field(description="还款方式")
    status: str = Field(default="pending", description="状态：pending/paid/overdue")


class ContractRegistration(BaseModel):
    """合同登记信息"""
    business_id: str = Field(description="业务编号")
    contract_number: str = Field(description="合同编号")
    contract_type: str = Field(description="合同类型")
    loan_amount: Decimal = Field(description="贷款金额")
    loan_term: int = Field(description="贷款期限（天）")
    interest_rate: Decimal = Field(description="利率")
    rate_type: str = Field(description="利率类型：fixed/floating")
    signing_date: datetime = Field(description="签署日期")
    start_date: datetime = Field(description="起始日期")
    end_date: datetime = Field(description="到期日期")
    borrower: str = Field(description="借款人")
    guarantor: Optional[str] = Field(default=None, description="担保人")
    status: str = Field(default="active", description="状态")


class PricingInfo(BaseModel):
    """定价信息"""
    business_id: str = Field(description="业务编号")
    base_rate: Decimal = Field(description="基准利率")
    spread: Decimal = Field(description="利差")
    final_rate: Decimal = Field(description="最终利率")
    rate_type: str = Field(description="利率类型：fixed/floating")
    pricing_date: datetime = Field(description="定价日期")
    reference_rate: Optional[str] = Field(default=None, description="参考利率：LPR/LIBOR等")


class CreditSystemData(BaseModel):
    """信贷系统完整数据"""
    quota: LoanQuota
    repayment_plans: List[RepaymentPlan]
    contract_registration: ContractRegistration
    pricing: PricingInfo


# ==================== 模拟数据存储 ====================

class CreditSystemMockService:
    """信贷系统模拟服务"""
    
    def __init__(self):
        """初始化服务"""
        self._data: Dict[str, CreditSystemData] = {}
        self._load_mock_data()
        logger.info("Initialized CreditSystemMockService")
    
    def _load_mock_data(self):
        """加载模拟数据"""
        # 模拟数据 1: 标准流动资金贷款
        self._data["BIZ2024001"] = CreditSystemData(
            quota=LoanQuota(
                business_id="BIZ2024001",
                customer_name="某某科技有限公司",
                credit_code="91110000MA001234XX",
                quota_amount=Decimal("5000000.00"),
                used_amount=Decimal("1000000.00"),
                available_amount=Decimal("4000000.00"),
                quota_start_date=datetime(2024, 1, 1),
                quota_end_date=datetime(2025, 12, 31),
                currency="CNY"
            ),
            repayment_plans=[
                RepaymentPlan(
                    business_id="BIZ2024001",
                    period_number=i,
                    repayment_date=datetime(2024, 1, 20) + timedelta(days=30*i),
                    principal_amount=Decimal("83333.33"),
                    interest_amount=Decimal("4583.33"),
                    total_amount=Decimal("87916.66"),
                    repayment_method="等额本息",
                    status="pending"
                )
                for i in range(1, 13)
            ],
            contract_registration=ContractRegistration(
                business_id="BIZ2024001",
                contract_number="HT2024001",
                contract_type="流动资金借款合同",
                loan_amount=Decimal("1000000.00"),
                loan_term=365,
                interest_rate=Decimal("0.055"),
                rate_type="fixed",
                signing_date=datetime(2024, 1, 1),
                start_date=datetime(2024, 1, 1),
                end_date=datetime(2024, 12, 31),
                borrower="张三",
                guarantor="某某公司",
                status="active"
            ),
            pricing=PricingInfo(
                business_id="BIZ2024001",
                base_rate=Decimal("0.0385"),
                spread=Decimal("0.0165"),
                final_rate=Decimal("0.055"),
                rate_type="fixed",
                pricing_date=datetime(2024, 1, 1),
                reference_rate="LPR"
            )
        )
        
        # 模拟数据 2: 测试用例
        self._data["TEST_DOC_001"] = CreditSystemData(
            quota=LoanQuota(
                business_id="TEST_DOC_001",
                customer_name="测试企业",
                credit_code="91110000MA999999XX",
                quota_amount=Decimal("2000000.00"),
                used_amount=Decimal("1000000.00"),
                available_amount=Decimal("1000000.00"),
                quota_start_date=datetime(2024, 1, 1),
                quota_end_date=datetime(2024, 12, 31),
                currency="CNY"
            ),
            repayment_plans=[
                RepaymentPlan(
                    business_id="TEST_DOC_001",
                    period_number=i,
                    repayment_date=datetime(2024, 1, 20) + timedelta(days=30*i),
                    principal_amount=Decimal("83333.33"),
                    interest_amount=Decimal("4583.33"),
                    total_amount=Decimal("87916.66"),
                    repayment_method="等额本息",
                    status="pending"
                )
                for i in range(1, 13)
            ],
            contract_registration=ContractRegistration(
                business_id="TEST_DOC_001",
                contract_number="HT2024001",
                contract_type="流动资金借款合同",
                loan_amount=Decimal("1000000.00"),
                loan_term=365,
                interest_rate=Decimal("0.055"),
                rate_type="fixed",
                signing_date=datetime(2024, 1, 1),
                start_date=datetime(2024, 1, 1),
                end_date=datetime(2024, 12, 31),
                borrower="张三",
                guarantor="某某公司",
                status="active"
            ),
            pricing=PricingInfo(
                business_id="TEST_DOC_001",
                base_rate=Decimal("0.0385"),
                spread=Decimal("0.0165"),
                final_rate=Decimal("0.055"),
                rate_type="fixed",
                pricing_date=datetime(2024, 1, 1),
                reference_rate="LPR"
            )
        )
        
        logger.info(f"Loaded {len(self._data)} mock credit system records")
    
    def get_quota(self, business_id: str) -> Optional[LoanQuota]:
        """获取贷款额度信息"""
        data = self._data.get(business_id)
        if data:
            logger.info(f"Retrieved quota for business_id: {business_id}")
            return data.quota
        logger.warning(f"No quota found for business_id: {business_id}")
        return None
    
    def get_repayment_plans(self, business_id: str) -> List[RepaymentPlan]:
        """获取还款计划"""
        data = self._data.get(business_id)
        if data:
            logger.info(f"Retrieved {len(data.repayment_plans)} repayment plans for business_id: {business_id}")
            return data.repayment_plans
        logger.warning(f"No repayment plans found for business_id: {business_id}")
        return []
    
    def get_contract_registration(self, business_id: str) -> Optional[ContractRegistration]:
        """获取合同登记信息"""
        data = self._data.get(business_id)
        if data:
            logger.info(f"Retrieved contract registration for business_id: {business_id}")
            return data.contract_registration
        logger.warning(f"No contract registration found for business_id: {business_id}")
        return None
    
    def get_pricing(self, business_id: str) -> Optional[PricingInfo]:
        """获取定价信息"""
        data = self._data.get(business_id)
        if data:
            logger.info(f"Retrieved pricing info for business_id: {business_id}")
            return data.pricing
        logger.warning(f"No pricing info found for business_id: {business_id}")
        return None
    
    def get_all_data(self, business_id: str) -> Optional[CreditSystemData]:
        """获取完整的信贷系统数据"""
        data = self._data.get(business_id)
        if data:
            logger.info(f"Retrieved complete credit system data for business_id: {business_id}")
            return data
        logger.warning(f"No data found for business_id: {business_id}")
        return None
    
    def add_mock_data(self, business_id: str, data: CreditSystemData):
        """添加模拟数据（用于测试）"""
        self._data[business_id] = data
        logger.info(f"Added mock data for business_id: {business_id}")
    
    def list_business_ids(self) -> List[str]:
        """列出所有业务编号"""
        return list(self._data.keys())


# 全局服务实例
_service: Optional[CreditSystemMockService] = None


def get_credit_system_service() -> CreditSystemMockService:
    """获取全局服务实例"""
    global _service
    if _service is None:
        _service = CreditSystemMockService()
    return _service
