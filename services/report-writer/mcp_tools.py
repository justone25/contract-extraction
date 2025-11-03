"""
Report Writer Service - 报告生成和回写服务
"""
import sys
import os
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from common.mcp_base import MCPToolBase, ToolInputSchema, MCPServer, MCPError, MCPErrorCode
from common.database import get_db, CheckReport, AuditTrail
from common.config import settings

from storage import MinIOStorage
from report_generator import ReportGenerator
from db_writer import DBWriter

logger = logging.getLogger(__name__)


class GenerateReportTool(MCPToolBase):
    """生成结构化报告工具"""
    
    def __init__(self):
        super().__init__(
            name="generate_report",
            description="生成结构化报告（JSON/PDF/HTML）并保存到对象存储。报告包含执行摘要、字段提取结果、规则执行详情和整改建议。"
        )
        self.storage = MinIOStorage()
        self.report_generator = ReportGenerator(self.storage)
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "business_id": {
                    "type": "string",
                    "description": "业务编号（必需）"
                },
                "batch_id": {
                    "type": "string",
                    "description": "规则执行的批次ID（可选，如果提供则直接使用，否则从 rule_engine 查询最新结果）"
                },
                "output_formats": {
                    "type": "array",
                    "description": "输出格式列表（可选），默认 ['json']",
                    "items": {
                        "type": "string",
                        "enum": ["json", "pdf", "html"]
                    }
                },
                "save_to_storage": {
                    "type": "boolean",
                    "description": "是否保存到对象存储（默认 true）"
                },
                "template_style": {
                    "type": "string",
                    "description": "报告模板风格（可选），默认 'standard'",
                    "enum": ["standard", "detailed"]
                }
            },
            required=["business_id"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行报告生成
        
        参数:
        - business_id: 业务编号
        - batch_id: 批次ID（可选）
        - output_formats: 输出格式列表
        - save_to_storage: 是否保存到存储
        - template_style: 模板风格
        
        返回:
        - 报告ID和下载链接
        """
        try:
            business_id = arguments.get("business_id")
            batch_id = arguments.get("batch_id")
            output_formats = arguments.get("output_formats", ["json"])
            save_to_storage = arguments.get("save_to_storage", True)
            template_style = arguments.get("template_style", "standard")
            
            if not business_id:
                raise ValueError("Missing required parameter: business_id")
            
            logger.info(f"Generating report for business_id: {business_id}, formats: {output_formats}")
            
            # 生成报告
            result = await self.report_generator.generate_report(
                business_id=business_id,
                batch_id=batch_id,
                output_formats=output_formats,
                save_to_storage=save_to_storage,
                template_style=template_style
            )
            
            return result
            
        except ValueError as e:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Error generating report: {e}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to generate report: {str(e)}"
            )


class SaveReportToDbTool(MCPToolBase):
    """保存报告到数据库工具"""
    
    def __init__(self):
        super().__init__(
            name="save_report_to_db",
            description="保存规则执行结果到数据库，记录审计日志。规则执行完成后应自动调用此工具。"
        )
        self.db_writer = DBWriter()
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "business_id": {
                    "type": "string",
                    "description": "业务编号（必需）"
                },
                "batch_id": {
                    "type": "string",
                    "description": "规则执行的批次ID（必需）"
                },
                "report_id": {
                    "type": "string",
                    "description": "报告ID（可选，如果已生成报告）"
                },
                "confirmation_status": {
                    "type": "string",
                    "description": "确认状态（可选），默认 'pending_manual_review'",
                    "enum": ["pending_manual_review", "approved_for_writeback", "rejected"]
                },
                "confirmed_by": {
                    "type": "string",
                    "description": "确认人（可选）"
                },
                "confirmation_notes": {
                    "type": "string",
                    "description": "确认备注（可选）"
                },
                "field_overrides": {
                    "type": "object",
                    "description": "字段人工修正值（可选）"
                }
            },
            required=["business_id", "batch_id"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行数据库回写
        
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
            business_id = arguments.get("business_id")
            batch_id = arguments.get("batch_id")
            report_id = arguments.get("report_id")
            confirmation_status = arguments.get("confirmation_status", "pending_manual_review")
            confirmed_by = arguments.get("confirmed_by")
            confirmation_notes = arguments.get("confirmation_notes")
            field_overrides = arguments.get("field_overrides")
            
            if not business_id:
                raise ValueError("Missing required parameter: business_id")
            if not batch_id:
                raise ValueError("Missing required parameter: batch_id")
            
            logger.info(f"Saving report to DB: business_id={business_id}, batch_id={batch_id}")
            
            # 保存到数据库
            result = await self.db_writer.save_report(
                business_id=business_id,
                batch_id=batch_id,
                report_id=report_id,
                confirmation_status=confirmation_status,
                confirmed_by=confirmed_by,
                confirmation_notes=confirmation_notes,
                field_overrides=field_overrides
            )
            
            return result
            
        except ValueError as e:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Error saving report to DB: {e}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to save report to DB: {str(e)}"
            )


class GetReportTool(MCPToolBase):
    """查询报告工具"""
    
    def __init__(self):
        super().__init__(
            name="get_report",
            description="根据 business_id 或 report_id 查询报告信息和下载链接"
        )
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "business_id": {
                    "type": "string",
                    "description": "业务编号（二选一）"
                },
                "report_id": {
                    "type": "string",
                    "description": "报告ID（二选一）"
                }
            },
            required=[]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行报告查询
        
        参数:
        - business_id: 业务编号（可选）
        - report_id: 报告ID（可选）
        
        返回:
        - 报告信息
        """
        try:
            business_id = arguments.get("business_id")
            report_id = arguments.get("report_id")
            
            if not business_id and not report_id:
                raise ValueError("Either business_id or report_id is required")
            
            db = next(get_db())
            try:
                if report_id:
                    # 按报告ID查询（实际上 report_id 就是 business_id 的另一种表示）
                    report = db.query(CheckReport).filter(
                        CheckReport.id == report_id
                    ).first()
                else:
                    # 按业务编号查询
                    report = db.query(CheckReport).filter(
                        CheckReport.business_id == business_id
                    ).first()
                
                if not report:
                    return {
                        "success": False,
                        "message": f"Report not found: {business_id or report_id}"
                    }
                
                return {
                    "success": True,
                    "report_id": report.id,
                    "business_id": report.business_id,
                    "total_rules": report.total_rules,
                    "passed_rules": report.passed_rules,
                    "warning_rules": report.warning_rules,
                    "error_rules": report.error_rules,
                    "confirmation_status": report.confirmation_status,
                    "report_json_url": report.report_json_url,
                    "report_pdf_url": report.report_pdf_url,
                    "created_at": report.created_at.isoformat() if report.created_at else None,
                    "updated_at": report.updated_at.isoformat() if report.updated_at else None
                }
            finally:
                db.close()
                
        except ValueError as e:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Error getting report: {e}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to get report: {str(e)}"
            )


# 创建 MCP 服务器实例
def create_mcp_server() -> MCPServer:
    """创建 MCP 服务器"""
    server = MCPServer()
    
    # 注册工具
    server.register_tool(GenerateReportTool())
    server.register_tool(SaveReportToDbTool())
    server.register_tool(GetReportTool())
    
    logger.info("Report Writer MCP Server initialized with 3 tools")
    
    return server


# 全局服务器实例
_mcp_server: MCPServer = None


def get_mcp_server() -> MCPServer:
    """获取全局 MCP 服务器实例"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = create_mcp_server()
    return _mcp_server








