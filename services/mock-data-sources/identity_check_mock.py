"""
身份核查模拟服务
提供身份证验证、黑名单检查等功能的模拟
"""
import logging
from typing import Dict, List, Optional, Set
from datetime import datetime
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================

class IdentityInfo(BaseModel):
    """身份信息"""
    name: str = Field(description="姓名")
    id_number: str = Field(description="身份证号")
    gender: str = Field(description="性别")
    birth_date: datetime = Field(description="出生日期")
    address: str = Field(description="地址")
    issuing_authority: str = Field(description="签发机关")
    valid_from: datetime = Field(description="有效期起始日期")
    valid_to: Optional[datetime] = Field(default=None, description="有效期截止日期，None表示长期")
    status: str = Field(default="valid", description="状态：valid/invalid/expired")


class IdentityVerificationResult(BaseModel):
    """身份验证结果"""
    name: str
    id_number: str
    is_valid: bool = Field(description="身份信息是否有效")
    is_match: bool = Field(description="姓名和身份证号是否匹配")
    is_expired: bool = Field(description="身份证是否过期")
    is_blacklisted: bool = Field(description="是否在黑名单中")
    verification_time: datetime = Field(default_factory=datetime.now)
    message: str = Field(description="验证消息")


class BlacklistRecord(BaseModel):
    """黑名单记录"""
    name: str
    id_number: str
    reason: str = Field(description="列入黑名单原因")
    list_date: datetime = Field(description="列入日期")
    list_type: str = Field(description="黑名单类型：credit/fraud/legal")
    severity: str = Field(description="严重程度：low/medium/high")


# ==================== 模拟数据存储 ====================

class IdentityCheckMockService:
    """身份核查模拟服务"""
    
    def __init__(self):
        """初始化服务"""
        self._identities: Dict[str, IdentityInfo] = {}
        self._blacklist: Set[str] = set()  # 存储身份证号
        self._blacklist_records: Dict[str, BlacklistRecord] = {}
        self._load_mock_data()
        logger.info("Initialized IdentityCheckMockService")
    
    def _load_mock_data(self):
        """加载模拟数据"""
        # 模拟身份数据 1: 张三
        identity1 = IdentityInfo(
            name="张三",
            id_number="110101199001011234",
            gender="男",
            birth_date=datetime(1990, 1, 1),
            address="北京市东城区某某街道1号",
            issuing_authority="北京市公安局东城分局",
            valid_from=datetime(2010, 1, 1),
            valid_to=datetime(2030, 1, 1),
            status="valid"
        )
        
        # 模拟身份数据 2: 李四
        identity2 = IdentityInfo(
            name="李四",
            id_number="110101198505055678",
            gender="男",
            birth_date=datetime(1985, 5, 5),
            address="北京市西城区某某路88号",
            issuing_authority="北京市公安局西城分局",
            valid_from=datetime(2015, 5, 5),
            valid_to=None,  # 长期
            status="valid"
        )
        
        # 模拟身份数据 3: 王五
        identity3 = IdentityInfo(
            name="王五",
            id_number="110101198808088901",
            gender="男",
            birth_date=datetime(1988, 8, 8),
            address="北京市朝阳区某某大街100号",
            issuing_authority="北京市公安局朝阳分局",
            valid_from=datetime(2018, 8, 8),
            valid_to=datetime(2028, 8, 8),
            status="valid"
        )
        
        # 模拟身份数据 4: 赵六
        identity4 = IdentityInfo(
            name="赵六",
            id_number="110101197606066789",
            gender="男",
            birth_date=datetime(1976, 6, 6),
            address="北京市海淀区某某路66号",
            issuing_authority="北京市公安局海淀分局",
            valid_from=datetime(2016, 6, 6),
            valid_to=datetime(2026, 6, 6),
            status="valid"
        )
        
        # 模拟身份数据 5: 测试用户（黑名单）
        identity5 = IdentityInfo(
            name="黑名单用户",
            id_number="110101198001011111",
            gender="男",
            birth_date=datetime(1980, 1, 1),
            address="北京市某区某街道",
            issuing_authority="北京市公安局",
            valid_from=datetime(2010, 1, 1),
            valid_to=datetime(2030, 1, 1),
            status="valid"
        )
        
        # 存储身份数据
        for identity in [identity1, identity2, identity3, identity4, identity5]:
            self._identities[identity.id_number] = identity
        
        # 添加黑名单记录
        blacklist_record = BlacklistRecord(
            name="黑名单用户",
            id_number="110101198001011111",
            reason="信用违约",
            list_date=datetime(2023, 1, 1),
            list_type="credit",
            severity="high"
        )
        self._blacklist.add(blacklist_record.id_number)
        self._blacklist_records[blacklist_record.id_number] = blacklist_record
        
        logger.info(f"Loaded {len(self._identities)} mock identity records")
        logger.info(f"Loaded {len(self._blacklist)} blacklist records")
    
    def verify_identity(self, name: str, id_number: str) -> IdentityVerificationResult:
        """验证身份信息"""
        logger.info(f"Verifying identity: name={name}, id_number={id_number}")
        
        # 检查身份证号是否存在
        identity = self._identities.get(id_number)
        
        if not identity:
            return IdentityVerificationResult(
                name=name,
                id_number=id_number,
                is_valid=False,
                is_match=False,
                is_expired=False,
                is_blacklisted=False,
                message="身份证号不存在"
            )
        
        # 检查姓名是否匹配
        is_match = identity.name == name
        
        # 检查是否过期
        is_expired = False
        if identity.valid_to:
            is_expired = datetime.now() > identity.valid_to
        
        # 检查是否在黑名单中
        is_blacklisted = id_number in self._blacklist
        
        # 判断是否有效
        is_valid = is_match and not is_expired and identity.status == "valid"
        
        # 生成消息
        if not is_match:
            message = "姓名与身份证号不匹配"
        elif is_expired:
            message = "身份证已过期"
        elif is_blacklisted:
            message = "该身份在黑名单中"
        elif identity.status != "valid":
            message = f"身份证状态异常：{identity.status}"
        else:
            message = "身份验证通过"
        
        result = IdentityVerificationResult(
            name=name,
            id_number=id_number,
            is_valid=is_valid,
            is_match=is_match,
            is_expired=is_expired,
            is_blacklisted=is_blacklisted,
            message=message
        )
        
        logger.info(f"Verification result: {result.message}")
        return result
    
    def get_identity_info(self, id_number: str) -> Optional[IdentityInfo]:
        """获取身份信息"""
        identity = self._identities.get(id_number)
        if identity:
            logger.info(f"Retrieved identity info for id_number: {id_number}")
            return identity
        logger.warning(f"No identity info found for id_number: {id_number}")
        return None
    
    def check_blacklist(self, id_number: str) -> bool:
        """检查是否在黑名单中"""
        is_blacklisted = id_number in self._blacklist
        logger.info(f"Blacklist check for {id_number}: {is_blacklisted}")
        return is_blacklisted
    
    def get_blacklist_record(self, id_number: str) -> Optional[BlacklistRecord]:
        """获取黑名单记录"""
        record = self._blacklist_records.get(id_number)
        if record:
            logger.info(f"Retrieved blacklist record for id_number: {id_number}")
            return record
        return None
    
    def add_to_blacklist(self, record: BlacklistRecord):
        """添加到黑名单（用于测试）"""
        self._blacklist.add(record.id_number)
        self._blacklist_records[record.id_number] = record
        logger.info(f"Added to blacklist: {record.name} ({record.id_number})")
    
    def remove_from_blacklist(self, id_number: str):
        """从黑名单移除（用于测试）"""
        if id_number in self._blacklist:
            self._blacklist.remove(id_number)
            if id_number in self._blacklist_records:
                del self._blacklist_records[id_number]
            logger.info(f"Removed from blacklist: {id_number}")
    
    def add_mock_identity(self, identity: IdentityInfo):
        """添加模拟身份数据（用于测试）"""
        self._identities[identity.id_number] = identity
        logger.info(f"Added mock identity: {identity.name} ({identity.id_number})")
    
    def list_identities(self) -> List[str]:
        """列出所有身份证号"""
        return list(self._identities.keys())


# 全局服务实例
_service: Optional[IdentityCheckMockService] = None


def get_identity_check_service() -> IdentityCheckMockService:
    """获取全局服务实例"""
    global _service
    if _service is None:
        _service = IdentityCheckMockService()
    return _service
