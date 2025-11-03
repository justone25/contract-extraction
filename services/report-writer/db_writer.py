"""
数据库回写服务
保存报告记录和审计日志
"""
import sys
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from common.database import get_db, CheckReport, AuditTrail
from rule_engine_client import RuleEngineClient

logger = logging.getLogger(__name__)


class DBWriter:
    """数据库回写服务"""
    
    def __init__(self):
        self.rule_engine_client = RuleEngineClient()
    
    async def save_report(
        self,
        business_id: str,
        batch_id: str,
        report_id: Optional[str] = None,
        confirmation_status: str = "pending_manual_review",
        confirmed_by: Optional[str] = None,
        confirmation_notes: Optional[str] = None,
        field_overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        保存报告到数据库
        
        参数:
        - business_id: 业务编号
        - batch_id: 批次ID
        - report_id: 报告ID（可选）
        - confirmation_status: 确认状态
        - confirmed_by: 确认人
        - confirmation_notes: 确认备注
        - field_overrides: 字段修正值
        
        返回:
        - 保存结果
        """
        try:
            # 1. 获取规则执行结果
            execution_summary = await self.rule_engine_client.get_execution_summary(batch_id)
            
            # 2. 生成报告ID（如果未提供）
            if not report_id:
                report_id = f"REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
            
            # 3. 保存到数据库
            db = next(get_db())
            try:
                # 检查是否已存在报告记录
                existing_report = db.query(CheckReport).filter(
                    CheckReport.business_id == business_id
                ).first()
                
                if existing_report:
                    # 更新现有记录
                    existing_report.total_rules = execution_summary.get("total_rules", 0)
                    existing_report.passed_rules = execution_summary.get("passed_rules", 0)
                    existing_report.warning_rules = execution_summary.get("warning_rules", 0)
                    existing_report.error_rules = execution_summary.get("error_rules", 0)
                    existing_report.confirmation_status = confirmation_status
                    existing_report.updated_at = datetime.now()
                    
                    if report_id:
                        existing_report.id = report_id
                    
                    db_record_id = existing_report.id
                    db.commit()
                    
                    logger.info(f"Updated report record: {db_record_id}")
                else:
                    # 创建新记录
                    new_report = CheckReport(
                        id=report_id,
                        business_id=business_id,
                        total_rules=execution_summary.get("total_rules", 0),
                        passed_rules=execution_summary.get("passed_rules", 0),
                        warning_rules=execution_summary.get("warning_rules", 0),
                        error_rules=execution_summary.get("error_rules", 0),
                        confirmation_status=confirmation_status,
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    db.add(new_report)
                    db.commit()
                    db.refresh(new_report)
                    
                    db_record_id = new_report.id
                    logger.info(f"Created new report record: {db_record_id}")
                
                # 4. 记录审计日志
                audit_details = {
                    "batch_id": batch_id,
                    "report_id": report_id,
                    "total_rules": execution_summary.get("total_rules", 0),
                    "passed_rules": execution_summary.get("passed_rules", 0),
                    "warning_rules": execution_summary.get("warning_rules", 0),
                    "error_rules": execution_summary.get("error_rules", 0),
                    "confirmation_status": confirmation_status
                }
                
                if confirmed_by:
                    audit_details["confirmed_by"] = confirmed_by
                if confirmation_notes:
                    audit_details["confirmation_notes"] = confirmation_notes
                if field_overrides:
                    audit_details["field_overrides"] = field_overrides
                
                audit_log = AuditTrail(
                    business_id=business_id,
                    action="report_saved",
                    actor=confirmed_by or "system",
                    details=audit_details,
                    timestamp=datetime.now()
                )
                db.add(audit_log)
                db.commit()
                
                logger.info(f"Saved audit log for business_id: {business_id}")
                
                return {
                    "success": True,
                    "db_record_id": db_record_id,
                    "report_id": report_id,
                    "confirmation_status": confirmation_status,
                    "saved_at": datetime.now().isoformat()
                }
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error saving report to DB: {e}", exc_info=True)
            raise
    
    async def update_confirmation_status(
        self,
        business_id: str,
        confirmation_status: str,
        confirmed_by: str,
        confirmation_notes: Optional[str] = None,
        field_overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        更新确认状态
        
        参数:
        - business_id: 业务编号
        - confirmation_status: 确认状态
        - confirmed_by: 确认人
        - confirmation_notes: 确认备注
        - field_overrides: 字段修正值
        
        返回:
        - 更新结果
        """
        try:
            db = next(get_db())
            try:
                report = db.query(CheckReport).filter(
                    CheckReport.business_id == business_id
                ).first()
                
                if not report:
                    raise ValueError(f"Report not found for business_id: {business_id}")
                
                # 更新确认状态
                report.confirmation_status = confirmation_status
                report.updated_at = datetime.now()
                
                # 记录审计日志
                audit_details = {
                    "action": "confirmation_status_updated",
                    "old_status": report.confirmation_status,  # 这个会获取到旧值
                    "new_status": confirmation_status,
                    "confirmation_notes": confirmation_notes,
                    "field_overrides": field_overrides
                }
                
                audit_log = AuditTrail(
                    business_id=business_id,
                    action="confirmation_status_updated",
                    actor=confirmed_by,
                    details=audit_details,
                    timestamp=datetime.now()
                )
                db.add(audit_log)
                db.commit()
                
                logger.info(f"Updated confirmation status for business_id: {business_id}")
                
                return {
                    "success": True,
                    "business_id": business_id,
                    "confirmation_status": confirmation_status,
                    "updated_at": datetime.now().isoformat()
                }
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error updating confirmation status: {e}", exc_info=True)
            raise








