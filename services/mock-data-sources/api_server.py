"""
Mock Data Sources HTTP API Server
提供 REST API 接口供其他服务调用
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import ORJSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn
import logging

from credit_system_mock import get_credit_system_service
from enterprise_info_mock import get_enterprise_info_service
from identity_check_mock import get_identity_check_service

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用，使用 ORJSONResponse 自动处理中文不转义
app = FastAPI(
    title="Mock Data Sources API",
    description="模拟外部数据源的 HTTP API 接口",
    version="1.0.0",
    default_response_class=ORJSONResponse
)

# 初始化服务
credit_system = get_credit_system_service()
enterprise_info = get_enterprise_info_service()
identity_check = get_identity_check_service()


# ============================================================================
# 信贷系统 API
# ============================================================================

@app.get("/api/credit-system/get_quota_info")
async def get_quota_info(business_id: str = Query(..., description="业务编号")):
    """获取额度信息"""
    try:
        logger.info(f"Getting quota info for business_id: {business_id}")
        data = credit_system.get_quota(business_id)
        
        if data:
            return {
                "status": "success",
                "data": data.model_dump(mode='json')
            }
        else:
            raise HTTPException(status_code=404, detail=f"No quota info found for business_id: {business_id}")
    except Exception as e:
        logger.error(f"Error getting quota info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/credit-system/get_repayment_plan")
async def get_repayment_plan(business_id: str = Query(..., description="业务编号")):
    """获取还款计划"""
    try:
        logger.info(f"Getting repayment plan for business_id: {business_id}")
        plans = credit_system.get_repayment_plans(business_id)
        
        if plans:
            return {
                "status": "success",
                "data": [p.model_dump(mode='json') for p in plans]
            }
        else:
            raise HTTPException(status_code=404, detail=f"No repayment plan found for business_id: {business_id}")
    except Exception as e:
        logger.error(f"Error getting repayment plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/credit-system/get_contract_info")
async def get_contract_info(business_id: str = Query(..., description="业务编号")):
    """获取合同登记信息"""
    try:
        logger.info(f"Getting contract info for business_id: {business_id}")
        data = credit_system.get_contract_registration(business_id)
        
        if data:
            return {
                "status": "success",
                "data": data.model_dump(mode='json')
            }
        else:
            raise HTTPException(status_code=404, detail=f"No contract info found for business_id: {business_id}")
    except Exception as e:
        logger.error(f"Error getting contract info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/credit-system/get_pricing_info")
async def get_pricing_info(business_id: str = Query(..., description="业务编号")):
    """获取定价信息"""
    try:
        logger.info(f"Getting pricing info for business_id: {business_id}")
        data = credit_system.get_pricing(business_id)
        
        if data:
            return {
                "status": "success",
                "data": data.model_dump(mode='json')
            }
        else:
            raise HTTPException(status_code=404, detail=f"No pricing info found for business_id: {business_id}")
    except Exception as e:
        logger.error(f"Error getting pricing info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 企业信息 API
# ============================================================================

@app.get("/api/enterprise-info")
async def get_enterprise_info(
    identifier: str = Query(..., description="企业名称或统一社会信用代码")
):
    """获取企业信息（支持企业名称或信用代码查询）"""
    try:
        logger.info(f"Getting enterprise info for identifier: {identifier}")
        
        # 尝试按名称查询
        data = enterprise_info.get_by_name(identifier)
        
        # 如果按名称没找到，尝试按信用代码查询
        if not data:
            data = enterprise_info.get_by_credit_code(identifier)
        
        if data:
            return {
                "status": "success",
                "data": {
                    "basic_info": data.basic_info.model_dump(mode='json'),
                    "shareholders": [s.model_dump(mode='json') for s in data.shareholders]
                }
            }
        else:
            raise HTTPException(status_code=404, detail=f"No enterprise found for identifier: {identifier}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting enterprise info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/enterprise-info/verify-legal-rep")
async def verify_legal_representative(
    enterprise_name: str = Query(..., description="企业名称"),
    legal_representative: str = Query(..., description="法定代表人姓名")
):
    """验证法定代表人"""
    try:
        logger.info(f"Verifying legal representative for {enterprise_name}: {legal_representative}")
        is_valid = enterprise_info.verify_legal_representative(enterprise_name, legal_representative)
        
        return {
            "status": "success",
            "data": {
                "enterprise_name": enterprise_name,
                "legal_representative": legal_representative,
                "is_valid": is_valid,
                "message": "验证通过" if is_valid else "法定代表人不匹配"
            }
        }
    except Exception as e:
        logger.error(f"Error verifying legal representative: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/enterprise-info/verify-credit-code")
async def verify_credit_code(
    enterprise_name: str = Query(..., description="企业名称"),
    credit_code: str = Query(..., description="统一社会信用代码")
):
    """验证统一社会信用代码"""
    try:
        logger.info(f"Verifying credit code for {enterprise_name}: {credit_code}")
        is_valid = enterprise_info.verify_credit_code(enterprise_name, credit_code)
        
        return {
            "status": "success",
            "data": {
                "enterprise_name": enterprise_name,
                "credit_code": credit_code,
                "is_valid": is_valid,
                "message": "验证通过" if is_valid else "统一社会信用代码不匹配"
            }
        }
    except Exception as e:
        logger.error(f"Error verifying credit code: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 身份核查 API
# ============================================================================

@app.get("/api/identity-check")
async def check_identity(
    id_number: str = Query(..., description="身份证号"),
    name: str = Query(..., description="姓名")
):
    """验证身份信息"""
    try:
        logger.info(f"Checking identity for {name}: {id_number}")
        result = identity_check.verify_identity(name, id_number)
        
        return {
            "status": "success",
            "data": result.model_dump(mode='json')
        }
    except Exception as e:
        logger.error(f"Error checking identity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/identity-check/info")
async def get_identity_info(
    id_number: str = Query(..., description="身份证号")
):
    """获取身份信息详情"""
    try:
        logger.info(f"Getting identity info for: {id_number}")
        info = identity_check.get_identity_info(id_number)
        
        if info:
            return {
                "status": "success",
                "data": info.model_dump(mode='json')
            }
        else:
            raise HTTPException(status_code=404, detail=f"No identity info found for id_number: {id_number}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting identity info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/identity-check/blacklist")
async def check_blacklist(
    id_number: str = Query(..., description="身份证号")
):
    """检查黑名单"""
    try:
        logger.info(f"Checking blacklist for: {id_number}")
        is_blacklisted = identity_check.check_blacklist(id_number)
        
        data = {
            "id_number": id_number,
            "is_blacklisted": is_blacklisted,
            "message": "在黑名单中" if is_blacklisted else "不在黑名单中"
        }
        
        # 如果在黑名单中，获取详细记录
        if is_blacklisted:
            record = identity_check.get_blacklist_record(id_number)
            if record:
                data["blacklist_record"] = record.model_dump(mode='json')
        
        return {
            "status": "success",
            "data": data
        }
    except Exception as e:
        logger.error(f"Error checking blacklist: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 健康检查
# ============================================================================

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "mock-data-sources",
        "version": "1.0.0"
    }


@app.get("/api/credit-system/list_business_ids")
async def list_business_ids():
    """列出所有可用的业务编号"""
    try:
        business_ids = credit_system.list_business_ids()
        return {
            "status": "success",
            "data": {
                "business_ids": business_ids,
                "count": len(business_ids),
                "message": f"当前共有 {len(business_ids)} 个可用的业务编号"
            }
        }
    except Exception as e:
        logger.error(f"Error listing business IDs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/credit-system/check_business_id")
async def check_business_id(business_id: str = Query(..., description="业务编号")):
    """检查业务编号是否存在"""
    try:
        data = credit_system.get_all_data(business_id)
        exists = data is not None
        
        # 如果不存在，提供可用的业务编号列表
        available_ids = []
        if not exists:
            available_ids = credit_system.list_business_ids()
        
        return {
            "status": "success",
            "data": {
                "business_id": business_id,
                "exists": exists,
                "available_business_ids": available_ids if not exists else None,
                "message": f"业务编号 {business_id} {'存在' if exists else '不存在，可用的业务编号: ' + ', '.join(available_ids)}"
            }
        }
    except Exception as e:
        logger.error(f"Error checking business ID: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "Mock Data Sources API",
        "version": "1.0.0",
        "endpoints": {
            "credit_system": [
                "/api/credit-system/get_quota_info",
                "/api/credit-system/get_repayment_plan",
                "/api/credit-system/get_contract_info",
                "/api/credit-system/get_pricing_info",
                "/api/credit-system/list_business_ids",
                "/api/credit-system/check_business_id"
            ],
            "enterprise_info": [
                "/api/enterprise-info",
                "/api/enterprise-info/verify-legal-rep",
                "/api/enterprise-info/verify-credit-code"
            ],
            "identity_check": [
                "/api/identity-check",
                "/api/identity-check/info",
                "/api/identity-check/blacklist"
            ]
        },
        "docs": "/docs"
    }


if __name__ == "__main__":
    logger.info("Starting Mock Data Sources API Server on port 8083...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8083,
        log_level="info"
    )
