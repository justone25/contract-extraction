"""
报告生成器
生成 JSON、HTML、PDF 格式的报告
"""
import sys
import os
import logging
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from io import BytesIO
from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from storage import MinIOStorage
from rule_engine_client import RuleEngineClient
from common.database import get_db, ContractDocument, ExtractedField

logger = logging.getLogger(__name__)

# 检查 WeasyPrint 是否可用
try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    logger.warning("WeasyPrint not available, PDF generation will be disabled")


class ReportGenerator:
    """报告生成器"""
    
    def __init__(self, storage: MinIOStorage):
        self.storage = storage
        self.rule_engine_client = RuleEngineClient()
        
        # 初始化 Jinja2 环境
        template_dir = os.path.join(os.path.dirname(__file__), 'templates')
        self.jinja_env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )
        
        # 报告存储使用默认 bucket，但使用 reports/ 前缀
        self.report_bucket = self.storage.bucket_name
    
    async def generate_report(
        self,
        business_id: str,
        batch_id: Optional[str] = None,
        output_formats: List[str] = ["json"],
        save_to_storage: bool = True,
        template_style: str = "standard"
    ) -> Dict[str, Any]:
        """
        生成报告
        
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
            # 1. 获取规则执行结果
            logger.info(f"Fetching rule execution results for business_id: {business_id}, batch_id: {batch_id}")
            execution_summary = await self.rule_engine_client.get_latest_execution(business_id, batch_id)
            
            # 2. 获取字段提取结果
            db = next(get_db())
            try:
                documents = db.query(ContractDocument).filter(
                    ContractDocument.business_id == business_id
                ).all()
                
                extracted_fields = {}
                for doc in documents:
                    fields = db.query(ExtractedField).filter(
                        ExtractedField.document_id == doc.id
                    ).all()
                    extracted_fields[doc.id] = [
                        {
                            "field_name": f.field_name,
                            "raw_text": f.raw_text,
                            "standardized_value": f.standardized_value,
                            "confidence": float(f.confidence) if f.confidence else 0.0,
                            "needs_confirmation": f.needs_confirmation,
                            "extraction_method": f.extraction_method,
                            "source_location": f.source_location
                        }
                        for f in fields
                    ]
            finally:
                db.close()
            
            # 3. 构建报告数据
            report_id = f"REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
            report_data = self._build_report_data(
                report_id=report_id,
                business_id=business_id,
                batch_id=execution_summary.get("batch_id"),
                execution_summary=execution_summary,
                extracted_fields=extracted_fields,
                template_style=template_style
            )
            
            # 4. 生成各种格式的报告
            report_urls = {}
            
            if "json" in output_formats:
                json_url = await self._generate_json_report(report_id, report_data, save_to_storage)
                report_urls["json"] = json_url
            
            if "html" in output_formats:
                html_url = await self._generate_html_report(report_id, report_data, template_style, save_to_storage)
                report_urls["html"] = html_url
            
            if "pdf" in output_formats:
                if not WEASYPRINT_AVAILABLE:
                    logger.warning("WeasyPrint not available, skipping PDF generation")
                else:
                    pdf_url = await self._generate_pdf_report(report_id, report_data, template_style, save_to_storage)
                    report_urls["pdf"] = pdf_url
            
            return {
                "report_id": report_id,
                "business_id": business_id,
                "batch_id": execution_summary.get("batch_id"),
                "report_urls": report_urls,
                "generated_at": datetime.now().isoformat(),
                "formats": list(report_urls.keys())
            }
            
        except Exception as e:
            logger.error(f"Error generating report: {e}", exc_info=True)
            raise
    
    def _build_report_data(
        self,
        report_id: str,
        business_id: str,
        batch_id: Optional[str],
        execution_summary: Dict[str, Any],
        extracted_fields: Dict[str, List[Dict[str, Any]]],
        template_style: str
    ) -> Dict[str, Any]:
        """构建报告数据"""
        # 提取规则执行结果
        results = execution_summary.get("results", [])
        
        # 分类规则结果
        passed_rules = [r for r in results if r.get("passed", False)]
        warning_rules = [r for r in results if not r.get("passed", False) and r.get("severity") == "warning"]
        error_rules = [r for r in results if not r.get("passed", False) and r.get("severity") == "error"]
        
        # 构建整改建议（按严重级别排序）
        remediation_suggestions = []
        for rule in error_rules:
            remediation_suggestions.append({
                "rule_code": rule.get("rule_id", ""),
                "rule_name": rule.get("rule_name", ""),
                "severity": "error",
                "issue": rule.get("message", ""),
                "suggestion": rule.get("remedy_suggestion", ""),
                "evidence": rule.get("details", {})
            })
        
        for rule in warning_rules:
            remediation_suggestions.append({
                "rule_code": rule.get("rule_id", ""),
                "rule_name": rule.get("rule_name", ""),
                "severity": "warning",
                "issue": rule.get("message", ""),
                "suggestion": rule.get("remedy_suggestion", ""),
                "evidence": rule.get("details", {})
            })
        
        # 构建字段提取结果汇总
        all_fields = []
        fields_need_confirmation = []
        for doc_id, fields in extracted_fields.items():
            for field in fields:
                all_fields.append({
                    "document_id": doc_id,
                    **field
                })
                if field.get("needs_confirmation", False) or field.get("confidence", 1.0) < 0.9:
                    fields_need_confirmation.append({
                        "document_id": doc_id,
                        **field
                    })
        
        return {
            "report_id": report_id,
            "business_id": business_id,
            "batch_id": batch_id,
            "generated_at": datetime.now().isoformat(),
            "execution_summary": {
                "total_rules": execution_summary.get("total_rules", 0),
                "passed_rules": execution_summary.get("passed_rules", 0),
                "warning_rules": execution_summary.get("warning_rules", 0),
                "error_rules": execution_summary.get("error_rules", 0),
                "execution_status": execution_summary.get("execution_status", "unknown"),
                "start_time": execution_summary.get("start_time"),
                "end_time": execution_summary.get("end_time"),
                "duration_ms": execution_summary.get("duration_ms", 0)
            },
            "rule_results": {
                "passed": passed_rules,
                "warnings": warning_rules,
                "errors": error_rules,
                "all": results
            },
            "extracted_fields": {
                "all": all_fields,
                "need_confirmation": fields_need_confirmation,
                "total_count": len(all_fields),
                "low_confidence_count": len(fields_need_confirmation)
            },
            "remediation_suggestions": remediation_suggestions,
            "next_actions": {
                "fields_to_confirm": fields_need_confirmation,
                "issues_to_fix": remediation_suggestions
            }
        }
    
    async def _generate_json_report(
        self,
        report_id: str,
        report_data: Dict[str, Any],
        save_to_storage: bool
    ) -> str:
        """生成 JSON 格式报告"""
        json_content = json.dumps(report_data, ensure_ascii=False, indent=2)
        
        if save_to_storage:
            object_name = f"reports/{report_id}.json"
            file_data = BytesIO(json_content.encode('utf-8'))
            self.storage.upload_file(
                file_data=file_data,
                object_name=object_name,
                content_type="application/json"
            )
            # 生成预签名 URL（7天有效期）
            url = self.storage.get_file_url(object_name, expires=604800)
            return url
        else:
            # 不保存到存储，返回 base64 编码的内容
            import base64
            encoded = base64.b64encode(json_content.encode('utf-8')).decode('utf-8')
            return f"data:application/json;base64,{encoded}"
    
    async def _generate_html_report(
        self,
        report_id: str,
        report_data: Dict[str, Any],
        template_style: str,
        save_to_storage: bool
    ) -> str:
        """生成 HTML 格式报告"""
        # 加载模板
        template_name = f"report_{template_style}.html"
        try:
            template = self.jinja_env.get_template(template_name)
        except Exception as e:
            logger.warning(f"Template {template_name} not found, using default template")
            template = self.jinja_env.get_template("report_standard.html")
        
        # 渲染模板
        html_content = template.render(**report_data)
        
        if save_to_storage:
            object_name = f"reports/{report_id}.html"
            file_data = BytesIO(html_content.encode('utf-8'))
            self.storage.upload_file(
                file_data=file_data,
                object_name=object_name,
                content_type="text/html"
            )
            # 生成预签名 URL（7天有效期）
            url = self.storage.get_file_url(object_name, expires=604800)
            return url
        else:
            # 不保存到存储，返回 base64 编码的内容
            import base64
            encoded = base64.b64encode(html_content.encode('utf-8')).decode('utf-8')
            return f"data:text/html;base64,{encoded}"
    
    async def _generate_pdf_report(
        self,
        report_id: str,
        report_data: Dict[str, Any],
        template_style: str,
        save_to_storage: bool
    ) -> str:
        """生成 PDF 格式报告"""
        if not WEASYPRINT_AVAILABLE:
            raise Exception("WeasyPrint not available, cannot generate PDF")
        
        # 首先生成 HTML
        html_content = await self._generate_html_report(report_id, report_data, template_style, False)
        
        # 如果是 base64 编码的 HTML，解码它
        if html_content.startswith("data:text/html;base64,"):
            import base64
            html_content = base64.b64decode(html_content.split(",", 1)[1]).decode('utf-8')
        
        # 使用 WeasyPrint 将 HTML 转换为 PDF
        pdf_file = HTML(string=html_content).write_pdf()
        
        if save_to_storage:
            object_name = f"reports/{report_id}.pdf"
            file_data = BytesIO(pdf_file)
            self.storage.upload_file(
                file_data=file_data,
                object_name=object_name,
                content_type="application/pdf"
            )
            # 生成预签名 URL（7天有效期）
            url = self.storage.get_file_url(object_name, expires=604800)
            return url
        else:
            # 不保存到存储，返回 base64 编码的内容
            import base64
            encoded = base64.b64encode(pdf_file).decode('utf-8')
            return f"data:application/pdf;base64,{encoded}"

