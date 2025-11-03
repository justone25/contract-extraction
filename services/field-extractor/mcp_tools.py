"""
Field Extractor MCP 工具
实现字段提取的 MCP 工具接口
"""
import sys
import os
import logging
from typing import Any, Dict, List
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from common.mcp_base import MCPToolBase, ToolInputSchema, MCPServer, MCPError, MCPErrorCode

from field_extraction_service import (
    FieldExtractionService,
    FieldExtractionRequest,
    get_field_extraction_service
)
from field_persistence import FieldPersistenceService, get_field_persistence_service
from rule_field_mapping import (
    get_fields_by_rules, 
    parse_rule_set, 
    get_all_fields_for_document_type, 
    get_field_description,
    RULE_FIELD_MAPPING, 
    CURRENT_SCENARIO_RULES
)

logger = logging.getLogger(__name__)


class FieldExtractTool(MCPToolBase):
    """字段提取工具"""
    
    def __init__(self):
        super().__init__(
            name="field_extract",
            description="从合同文档中提取关键字段，支持模板匹配、LLM 提取和向量检索"
        )
        self.service = get_field_extraction_service()
        self.persistence = get_field_persistence_service()
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "document_id": {
                    "type": "string",
                    "description": "文档 ID"
                },
                "contract_text": {
                    "type": "string",
                    "description": "合同文本内容"
                },
                "fields": {
                    "type": "array",
                    "description": "要提取的字段列表",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field_name": {
                                "type": "string",
                                "description": "字段名称"
                            },
                            "field_description": {
                                "type": "string",
                                "description": "字段描述"
                            },
                            "field_type": {
                                "type": "string",
                                "description": "字段类型",
                                "enum": ["amount", "date", "rate", "term", "string"]
                            },
                            "extraction_method": {
                                "type": "string",
                                "description": "提取方法（可选）",
                                "enum": ["auto", "template", "llm"]
                            },
                            "patterns": {
                                "type": "array",
                                "description": "正则模式（可选）",
                                "items": {"type": "string"}
                            }
                        },
                        "required": ["field_name", "field_description", "field_type"]
                    }
                },
                "save_to_db": {
                    "type": "boolean",
                    "description": "是否保存到数据库（默认 true）"
                },
                "use_vector_search": {
                    "type": "boolean",
                    "description": "是否使用向量检索（默认 false）"
                }
            },
            required=["document_id", "contract_text", "fields"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行字段提取
        
        参数:
        - document_id: 文档 ID
        - contract_text: 合同文本
        - fields: 字段列表
        - save_to_db: 是否保存到数据库
        - use_vector_search: 是否使用向量检索
        
        返回:
        - 提取结果
        """
        try:
            # 提取参数
            document_id = arguments.get("document_id")
            contract_text = arguments.get("contract_text")
            fields = arguments.get("fields", [])
            save_to_db = arguments.get("save_to_db", True)
            use_vector_search = arguments.get("use_vector_search", False)
            
            # 验证必需参数
            if not document_id:
                raise ValueError("Missing required parameter: document_id")
            if not contract_text:
                raise ValueError("Missing required parameter: contract_text")
            
            # 如果 fields 为空，尝试自动获取
            if not fields:
                logger.warning(f"fields parameter is missing for document {document_id}, attempting to auto-fetch...")
                
                # 尝试从数据库查询文档类型
                document_type = None
                try:
                    # 添加 common 目录到路径以导入 database
                    import sys
                    common_path = os.path.join(os.path.dirname(__file__), '../common')
                    if common_path not in sys.path:
                        sys.path.insert(0, common_path)
                    from database import SessionLocal, ContractDocument
                    db = SessionLocal()
                    try:
                        document = db.query(ContractDocument).filter(
                            ContractDocument.id == document_id
                        ).first()
                        if document and document.contract_type:
                            document_type = document.contract_type
                            logger.info(f"Found document_type '{document_type}' for document {document_id}")
                    finally:
                        db.close()
                except Exception as e:
                    logger.warning(f"Failed to query document type from database: {e}")
                
                # 如果找到了文档类型，自动获取字段列表
                if document_type:
                    # 获取该文档类型的所有字段
                    field_names = get_all_fields_for_document_type(document_type, only_current_scenario=True)
                    
                    if field_names:
                        # 转换为 field_extract 需要的格式
                        fields = []
                        for field_name in field_names:
                            fields.append({
                                "field_name": field_name,
                                "field_description": get_field_description(field_name),
                                "field_type": self._infer_field_type(field_name)
                            })
                        logger.info(f"Auto-fetched {len(fields)} fields for document_type '{document_type}'")
                    else:
                        logger.warning(f"No fields found for document_type '{document_type}'")
                        raise ValueError(
                            f"Missing required parameter: fields. "
                            f"Document type '{document_type}' has no fields defined. "
                            f"Please call get_fields_by_rules first to get the field list."
                        )
                else:
                    # 无法自动获取，提供明确的错误信息
                    raise ValueError(
                        "Missing required parameter: fields. "
                        "Cannot auto-fetch fields because document_type is not available. "
                        "Please call get_fields_by_rules first to get the field list, "
                        "or ensure the document exists in the database with a valid contract_type."
                    )
            
            # 最终验证 fields
            if not fields:
                raise ValueError("Missing required parameter: fields")
            
            logger.info(f"Extracting {len(fields)} fields from document {document_id}")
            
            # 创建提取请求
            requests = []
            for field in fields:
                request = FieldExtractionRequest(
                    document_id=document_id,
                    field_name=field.get("field_name"),
                    field_description=field.get("field_description"),
                    field_type=field.get("field_type"),
                    extraction_method=field.get("extraction_method", "auto"),
                    patterns=field.get("patterns"),
                    use_vector_search=use_vector_search
                )
                requests.append(request)
            
            # 批量提取字段
            results = await self.service.extract_multiple_fields(requests, contract_text)
            valid_results = [
                r for r in results
                if r.success and not r.needs_confirmation and r.standardized_value is not None
            ]
            
            # 保存到数据库
            if save_to_db:
                try:
                    field_ids = self.persistence.save_extraction_results(
                        document_id=document_id,
                        results=results
                    )
                    logger.info(f"Saved {len(field_ids)} extraction results to database")
                except Exception as e:
                    logger.error(f"Failed to save to database: {e}")
                    # 不阻断流程，继续返回结果
            
            # 格式化返回结果
            return {
                "document_id": document_id,
                "total_fields": len(results),
                "successful_fields": len(valid_results),
                "high_confidence_fields": sum(
                    1 for r in valid_results if r.confidence >= self.service.high_confidence_threshold
                ),
                "needs_confirmation": sum(1 for r in results if r.needs_confirmation),
                "valid_field_values": {
                    r.field_name: r.standardized_value for r in valid_results
                },
                "fields": [
                    {
                        "field_name": r.field_name,
                        "raw_text": r.raw_text,
                        "standardized_value": r.standardized_value,
                        "confidence": float(r.confidence) if r.confidence else 0.0,
                        "confidence_level": r.confidence_level.value if r.confidence_level else "low",
                        "needs_confirmation": r.needs_confirmation,
                        "extraction_method": r.extraction_method.value if r.extraction_method else "unknown",
                        "source_location": r.source_location,
                        "reasoning": r.reasoning,
                        "success": r.success,
                        "error_message": r.error_message
                    }
                    for r in results
                ]
            }
            
        except ValueError as e:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Error in field extraction: {e}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Field extraction failed: {str(e)}"
            )


class FieldConfirmTool(MCPToolBase):
    """字段确认工具"""
    
    def __init__(self):
        super().__init__(
            name="field_confirm",
            description="确认或修改提取的字段值"
        )
        self.persistence = get_field_persistence_service()
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "field_id": {
                    "type": "integer",
                    "description": "字段 ID"
                },
                "confirmed_value": {
                    "type": "object",
                    "description": "确认后的值"
                },
                "confirmed_by": {
                    "type": "string",
                    "description": "确认人"
                }
            },
            required=["field_id", "confirmed_value", "confirmed_by"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行字段确认
        
        参数:
        - field_id: 字段 ID
        - confirmed_value: 确认后的值
        - confirmed_by: 确认人
        
        返回:
        - 确认结果
        """
        try:
            field_id = arguments.get("field_id")
            confirmed_value = arguments.get("confirmed_value")
            confirmed_by = arguments.get("confirmed_by")
            
            if not field_id:
                raise ValueError("Missing required parameter: field_id")
            if confirmed_value is None:
                raise ValueError("Missing required parameter: confirmed_value")
            if not confirmed_by:
                raise ValueError("Missing required parameter: confirmed_by")
            
            logger.info(f"Confirming field {field_id} by {confirmed_by}")
            
            # 更新字段确认
            success = self.persistence.update_field_confirmation(
                field_id=field_id,
                confirmed_value=confirmed_value,
                confirmed_by=confirmed_by
            )
            
            if success:
                return {
                    "success": True,
                    "field_id": field_id,
                    "message": "Field confirmed successfully"
                }
            else:
                return {
                    "success": False,
                    "field_id": field_id,
                    "message": "Field not found or update failed"
                }
                
        except ValueError as e:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Error in field confirmation: {e}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Field confirmation failed: {str(e)}"
            )


class GetFieldsByRulesTool(MCPToolBase):
    """根据规则列表确定需要提取的字段"""
    
    def __init__(self):
        super().__init__(
            name="get_fields_by_rules",
            description="根据规则代码列表和文档类型，确定需要提取的字段列表。用于在用户选择规则后，自动确定需要提取哪些字段。"
        )
    
    def get_input_schema(self) -> ToolInputSchema:
        """获取输入 Schema"""
        return ToolInputSchema(
            type="object",
            properties={
                "rule_set": {
                    "type": "string",
                    "description": "规则集合字符串，支持格式：'R1-R20'（范围）、'R1,R2,R3'（列表）、'all'（全部）。如果不指定，返回该文档类型在当前场景下的所有字段。"
                },
                "document_type": {
                    "type": "string",
                    "description": "文档类型（必需）",
                    "enum": [
                        "loan_contract", "guarantee_contract", "mortgage_contract",
                        "pledge_contract", "financing_contract", "loan_voucher",
                        "withdrawal_application", "resolution", "credit_approval"
                    ]
                },
                "only_current_scenario": {
                    "type": "boolean",
                    "description": "是否只返回当前场景（R1-R20）的字段，默认 true"
                }
            },
            required=["document_type"]
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        """
        执行字段列表查询
        
        参数:
        - rule_set: 规则集合字符串（可选）
        - document_type: 文档类型（必需）
        - only_current_scenario: 是否只返回当前场景的字段
        
        返回:
        - 字段列表和详细信息
        """
        try:
            document_type = arguments.get("document_type")
            rule_set = arguments.get("rule_set")
            only_current_scenario = arguments.get("only_current_scenario", True)
            
            if not document_type:
                raise ValueError("Missing required parameter: document_type")
            
            # 解析规则集合
            if rule_set:
                rule_codes = parse_rule_set(rule_set)
                fields = get_fields_by_rules(rule_codes, document_type, only_current_scenario)
            else:
                # 如果没有指定规则集合，返回该文档类型在当前场景下的所有字段
                fields = get_all_fields_for_document_type(document_type, only_current_scenario)
                rule_codes = list(CURRENT_SCENARIO_RULES) if only_current_scenario else []
            
            # 构建字段详细信息
            field_details = []
            from rule_field_mapping import FIELD_DOCUMENT_TYPE_MAPPING, get_field_description
            for field in fields:
                # 获取字段的文档类型来源
                doc_types = FIELD_DOCUMENT_TYPE_MAPPING.get(field, [])
                
                # 获取字段相关的规则
                related_rules = []
                for rule_code, rule_fields in RULE_FIELD_MAPPING.items():
                    if field in rule_fields:
                        if not only_current_scenario or rule_code in CURRENT_SCENARIO_RULES:
                            related_rules.append(rule_code)
                
                field_details.append({
                    "field_name": field,
                    "field_description": get_field_description(field),  # 添加字段描述
                    "document_types": doc_types,
                    "related_rules": sorted(related_rules),
                    "field_type": self._infer_field_type(field)
                })
            
            return {
                "document_type": document_type,
                "rule_set": rule_set or "all",
                "only_current_scenario": only_current_scenario,
                "total_fields": len(fields),
                "fields": fields,
                "field_details": field_details
            }
            
        except ValueError as e:
            raise MCPError(
                MCPErrorCode.INVALID_PARAMS,
                str(e)
            )
        except Exception as e:
            logger.error(f"Error in get_fields_by_rules: {e}", exc_info=True)
            raise MCPError(
                MCPErrorCode.INTERNAL_ERROR,
                f"Failed to get fields by rules: {str(e)}"
            )
    
    def _infer_field_type(self, field_name: str) -> str:
        """根据字段名推断字段类型"""
        if "amount" in field_name.lower():
            return "amount"
        elif "date" in field_name.lower() or "term" in field_name.lower():
            return "date"
        elif "rate" in field_name.lower() or "interest" in field_name.lower():
            return "rate"
        elif "number" in field_name.lower() or "id" in field_name.lower():
            return "string"
        else:
            return "string"


# 创建 MCP 服务器实例
def create_mcp_server() -> MCPServer:
    """创建 MCP 服务器"""
    server = MCPServer()
    
    # 注册工具
    server.register_tool(FieldExtractTool())
    server.register_tool(FieldConfirmTool())
    server.register_tool(GetFieldsByRulesTool())
    
    logger.info("Field Extractor MCP Server initialized")
    
    return server


# 全局服务器实例
_mcp_server: MCPServer = None


def get_mcp_server() -> MCPServer:
    """获取全局 MCP 服务器实例"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = create_mcp_server()
    return _mcp_server
