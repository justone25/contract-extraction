"""
MCP 工具包装器
将 MCP 工具定义转换为 CrewAI Tool
根据 CrewAI 官方文档使用 BaseTool 继承方式
"""
import logging
import asyncio
import json
from typing import Any, Dict, Type, List, Optional, Union
from pydantic import BaseModel, Field, create_model, ValidationError, model_validator
from crewai.tools import BaseTool
from mcp.client import MCPClient, MCPError

logger = logging.getLogger(__name__)

# 导入字段转换提示词（只在 field_extract 工具中使用）
try:
    # 尝试多种导入方式以确保兼容性
    try:
        from prompts.field_extract_conversion_prompt import FIELD_EXTRACT_CONVERSION_PROMPT
    except ImportError:
        # 如果直接导入失败，尝试相对导入
        import sys
        import os
        # 获取 contract-agent 目录路径
        agent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if agent_dir not in sys.path:
            sys.path.insert(0, agent_dir)
        from prompts.field_extract_conversion_prompt import FIELD_EXTRACT_CONVERSION_PROMPT
except ImportError:
    # 如果导入失败，使用空字符串（不影响其他功能）
    FIELD_EXTRACT_CONVERSION_PROMPT = ""
    logger.warning("Failed to import FIELD_EXTRACT_CONVERSION_PROMPT, field_extract tool description will not be enhanced")


def _create_field_from_schema(prop_name: str, prop_def: Dict[str, Any], required: List[str]) -> tuple:
    """
    从 JSON Schema 定义创建 Pydantic Field
    
    Args:
        prop_name: 属性名称
        prop_def: 属性定义（JSON Schema）
        required: 必需字段列表
    
    Returns:
        (field_type, Field对象) 元组
    """
    prop_type = prop_def.get("type", "string")
    prop_description = prop_def.get("description", "")
    prop_default = ... if prop_name in required else None
    
    # 处理数组类型
    if prop_type == "array":
        items_def = prop_def.get("items", {})
        items_type = items_def.get("type", "string")
        
        # 如果items是object类型，需要创建嵌套模型
        if items_type == "object":
            items_properties = items_def.get("properties", {})
            items_required = items_def.get("required", [])
            
            # 创建嵌套的Pydantic模型
            nested_fields = {}
            for nested_name, nested_def in items_properties.items():
                nested_type = nested_def.get("type", "string")
                nested_desc = nested_def.get("description", "")
                nested_req = nested_name in items_required
                
                python_type = {
                    "string": str,
                    "integer": int,
                    "number": float,
                    "boolean": bool,
                    "array": list,
                    "object": dict
                }.get(nested_type, str)
                
                nested_default = ... if nested_req else None
                # 如果嵌套字段不是必需的，使用Optional类型
                nested_python_type = python_type
                if not nested_req:
                    nested_python_type = Optional[python_type]
                
                nested_fields[nested_name] = (
                    nested_python_type,
                    Field(default=nested_default, description=nested_desc)
                )
            
            # 创建嵌套模型类名
            nested_model_name = f"{prop_name.title().replace('_', '')}Item"
            if nested_fields:
                NestedModel = create_model(nested_model_name, **nested_fields)
            else:
                NestedModel = create_model(nested_model_name, __base__=BaseModel)
            
            return (List[NestedModel], Field(default=prop_default, description=prop_description))
        else:
            # 简单数组类型
            item_type = {
                "string": str,
                "integer": int,
                "number": float,
                "boolean": bool
            }.get(items_type, str)
            return (List[item_type], Field(default=prop_default, description=prop_description))
    
    # 处理object类型
    elif prop_type == "object":
        # 对于object类型，使用dict，让Pydantic进行验证
        return (dict, Field(default=prop_default, description=prop_description))
    
    # 处理基本类型
    else:
        python_type = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool
        }.get(prop_type, str)
        
        # 如果字段不是必需的，使用Optional类型允许None值
        if prop_name not in required:
            python_type = Optional[python_type]
        
        return (python_type, Field(default=prop_default, description=prop_description))


def create_crewai_tool(mcp_tool_def: Dict[str, Any], service_url: str) -> BaseTool:
    """
    将 MCP 工具定义转换为 CrewAI BaseTool
    
    使用动态创建 BaseTool 子类的方式，符合 CrewAI 最佳实践
    
    Args:
        mcp_tool_def: MCP 工具定义（从 tools/list 返回）
        service_url: MCP 服务 URL
    
    Returns:
        CrewAI BaseTool 实例
    """
    tool_name = mcp_tool_def.get("name", "unknown")
    tool_description = mcp_tool_def.get("description", "")
    
    # 🔥 动态增强 field_extract 工具的描述，添加字段转换提示
    # 这样 Agent 只在看到 field_extract 工具时才会看到字段转换的详细说明
    if tool_name == "field_extract" and FIELD_EXTRACT_CONVERSION_PROMPT:
        tool_description = f"{tool_description}\n\n{FIELD_EXTRACT_CONVERSION_PROMPT}"
        logger.debug("Enhanced field_extract tool description with conversion prompt")
    
    # 获取输入 schema
    input_schema = mcp_tool_def.get("inputSchema", {})
    properties = input_schema.get("properties", {})
    required = input_schema.get("required", [])
    
    # 创建参数 schema（Pydantic Model）
    schema_fields = {}
    for prop_name, prop_def in properties.items():
        field_type, field_obj = _create_field_from_schema(prop_name, prop_def, required)
        schema_fields[prop_name] = (field_type, field_obj)
    
    # 创建 Pydantic Model
    # 关键问题：CrewAI 的 BaseTool 在调用 _run 之前会使用 args_schema(**kwargs) 验证参数
    # 如果 kwargs 中包含 None 值，即使字段类型是 Optional[str]，Pydantic 验证也可能失败
    # 原因：CrewAI 可能在验证时填充了所有可选字段的默认值（None），然后进行类型验证
    # 解决方案：使用 model_validator 在验证前过滤 None 值，确保 Pydantic 只看到有效值
    if schema_fields:
        # 创建一个基础模型类，使用验证器过滤 None 值并自动补充 fields
        # 这个验证器会在 Pydantic 进行类型验证之前运行
        class BaseArgsSchema(BaseModel):
            # 允许额外字段，因为 CrewAI 会自动添加 security_context 等字段
            # 我们在验证前会过滤掉这些字段，只保留工具定义的参数
            model_config = {"extra": "ignore"}  # 忽略额外字段，而不是禁止
            
            @model_validator(mode='before')
            @classmethod
            def filter_and_auto_fill_fields(cls, data):
                """
                在验证前过滤掉 None 值、CrewAI 自动添加的字段，并自动补充 fields 参数
                
                这是关键：
                1. CrewAI 可能会传递 {'document_id': None, 'business_id': 'BIZ123'}
                2. CrewAI 还会自动添加 'security_context' 字段用于安全追踪
                3. 我们的工具定义只需要特定的参数，需要过滤掉其他字段
                4. 🔥 对于 field_extract 工具，如果缺少 fields，自动补充
                """
                if isinstance(data, dict):
                    # 定义工具允许的参数名称（从 schema_fields 中提取）
                    # 注意：这里我们不能直接访问 schema_fields，所以使用更通用的方法
                    # 只保留非 None 的值，并且过滤掉 CrewAI 的保留字段
                    crewai_reserved_fields = {'security_context', 'agent_fingerprint', 'task_fingerprint'}
                    
                    filtered = {
                        k: v for k, v in data.items() 
                        if v is not None and k not in crewai_reserved_fields
                    }
                    
                    # 🔥 关键修复：如果 field_extract 缺少 fields，自动补充
                    if tool_name == "field_extract" and "fields" not in filtered:
                        document_id = filtered.get("document_id")
                        if document_id:
                            logger.info(f"[Auto-fix] field_extract missing fields in validator, auto-fetching for document_id: {document_id}")
                            try:
                                # 尝试从数据库查询文档类型并自动获取字段列表
                                # 注意：contract-agent 服务可能没有安装 sqlalchemy，所以需要捕获导入错误
                                import sys
                                import os
                                
                                # 添加 field-extractor 服务路径以导入 rule_field_mapping
                                field_extractor_path = os.path.join(
                                    os.path.dirname(__file__), 
                                    '../../field-extractor'
                                )
                                if field_extractor_path not in sys.path:
                                    sys.path.insert(0, field_extractor_path)
                                
                                # 添加 common 路径以导入 database
                                common_path = os.path.join(
                                    os.path.dirname(__file__), 
                                    '../../common'
                                )
                                if common_path not in sys.path:
                                    sys.path.insert(0, common_path)
                                
                                # 尝试导入必要的模块（可能失败，如果 sqlalchemy 未安装）
                                try:
                                    from database import SessionLocal, ContractDocument
                                    from rule_field_mapping import get_all_fields_for_document_type, get_field_description
                                except ImportError as import_err:
                                    logger.debug(f"[Auto-fix] Cannot import database modules (sqlalchemy may not be installed): {import_err}")
                                    raise  # 重新抛出，让外层 except 处理
                                
                                # 查询文档类型
                                db = SessionLocal()
                                try:
                                    document = db.query(ContractDocument).filter(
                                        ContractDocument.id == document_id
                                    ).first()
                                    
                                    if document and document.contract_type:
                                        document_type = document.contract_type
                                        logger.info(f"[Auto-fix] Found document_type '{document_type}' for document {document_id}")
                                        
                                        # 获取字段列表
                                        field_names = get_all_fields_for_document_type(document_type, only_current_scenario=True)
                                        
                                        if field_names:
                                            # 转换字段格式
                                            def infer_field_type(field_name: str) -> str:
                                                """推断字段类型"""
                                                if "amount" in field_name.lower():
                                                    return "amount"
                                                elif "date" in field_name.lower() or "term" in field_name.lower():
                                                    return "date"
                                                elif "rate" in field_name.lower() or "interest" in field_name.lower():
                                                    return "rate"
                                                else:
                                                    return "string"
                                            
                                            fields = []
                                            for field_name in field_names:
                                                fields.append({
                                                    "field_name": field_name,
                                                    "field_description": get_field_description(field_name),
                                                    "field_type": infer_field_type(field_name)
                                                })
                                            
                                            # 自动补充 fields 参数
                                            filtered["fields"] = fields
                                            logger.info(f"[Auto-fix] Auto-filled {len(fields)} fields for document_type '{document_type}'")
                                        else:
                                            logger.warning(f"[Auto-fix] No fields found for document_type '{document_type}'")
                                    else:
                                        logger.warning(f"[Auto-fix] Document {document_id} not found or has no contract_type")
                                finally:
                                    db.close()
                            except ImportError as import_err:
                                # sqlalchemy 未安装，静默跳过自动填充功能
                                logger.warning(f"[Auto-fix] Database access not available (sqlalchemy not installed): {import_err}")
                                logger.warning(f"[Auto-fix] Cannot auto-fill fields. Agent should call get_fields_by_rules first.")
                                # 让验证错误自然发生，Agent 会处理并调用相应的工具
                            except Exception as e:
                                logger.warning(f"[Auto-fix] Failed to auto-fetch fields: {e}", exc_info=True)
                                # 如果自动获取失败，继续使用原始数据，让验证错误自然发生
                    
                    # 检查最终结果
                    if tool_name == "field_extract" and "fields" not in filtered:
                        logger.warning(f"[Auto-fix] field_extract still missing 'fields' parameter after auto-fill attempt. "
                                     f"Available keys: {list(filtered.keys())}")
                    
                    logger.debug(f"Filtered fields: {data} -> {filtered}")
                    return filtered
                return data
        
        ArgsSchema = create_model(
            f"{tool_name}Args",
            __base__=BaseArgsSchema,
            **schema_fields
        )
    else:
        # 如果没有参数，创建一个空的 schema
        ArgsSchema = create_model(f"{tool_name}Args", __base__=BaseModel)
    
    # 创建工具执行函数（同步包装异步函数）
    def tool_executor(**kwargs) -> Any:
        """工具执行函数"""
        client = MCPClient()
        try:
            # 预处理：过滤掉None值（CrewAI可能会传递None作为可选参数）
            # 这需要在验证之前完成，因为Pydantic验证可能不接受None值
            filtered_kwargs = {k: v for k, v in kwargs.items() if v is not None}
            
            # 🔥 关键修复：如果 field_extract 缺少 fields 参数，自动补充
            if tool_name == "field_extract" and "fields" not in filtered_kwargs:
                document_id = filtered_kwargs.get("document_id")
                if document_id:
                    logger.info(f"Auto-fetching fields for field_extract tool, document_id: {document_id}")
                    try:
                        # 尝试从数据库查询文档类型并自动获取字段列表
                        import sys
                        import os
                        # 添加 field-extractor 服务路径以导入 rule_field_mapping
                        field_extractor_path = os.path.join(
                            os.path.dirname(__file__), 
                            '../../field-extractor'
                        )
                        if field_extractor_path not in sys.path:
                            sys.path.insert(0, field_extractor_path)
                        
                        # 添加 common 路径以导入 database
                        common_path = os.path.join(
                            os.path.dirname(__file__), 
                            '../../common'
                        )
                        if common_path not in sys.path:
                            sys.path.insert(0, common_path)
                        
                        # 导入必要的模块
                        # 尝试导入必要的模块（可能失败，如果 sqlalchemy 未安装）
                        try:
                            from database import SessionLocal, ContractDocument
                            from rule_field_mapping import get_all_fields_for_document_type, get_field_description
                        except ImportError as import_err:
                            logger.debug(f"[Auto-fix] Cannot import database modules (sqlalchemy may not be installed): {import_err}")
                            raise  # 重新抛出，让外层 except 处理
                        
                        # 查询文档类型
                        db = SessionLocal()
                        try:
                            document = db.query(ContractDocument).filter(
                                ContractDocument.id == document_id
                            ).first()
                            
                            if document and document.contract_type:
                                document_type = document.contract_type
                                logger.info(f"Found document_type '{document_type}' for document {document_id}")
                                
                                # 获取字段列表
                                field_names = get_all_fields_for_document_type(document_type, only_current_scenario=True)
                                
                                if field_names:
                                    # 转换字段格式
                                    def infer_field_type(field_name: str) -> str:
                                        """推断字段类型"""
                                        if "amount" in field_name.lower():
                                            return "amount"
                                        elif "date" in field_name.lower() or "term" in field_name.lower():
                                            return "date"
                                        elif "rate" in field_name.lower() or "interest" in field_name.lower():
                                            return "rate"
                                        else:
                                            return "string"
                                    
                                    fields = []
                                    for field_name in field_names:
                                        fields.append({
                                            "field_name": field_name,
                                            "field_description": get_field_description(field_name),
                                            "field_type": infer_field_type(field_name)
                                        })
                                    
                                    # 自动补充 fields 参数
                                    filtered_kwargs["fields"] = fields
                                    logger.info(f"Auto-filled {len(fields)} fields for document_type '{document_type}'")
                                else:
                                    logger.warning(f"No fields found for document_type '{document_type}'")
                            else:
                                logger.warning(f"Document {document_id} not found or has no contract_type")
                        finally:
                            db.close()
                    except ImportError:
                        # sqlalchemy 未安装，静默跳过自动填充功能
                        logger.debug("[Auto-fix] Database access not available (sqlalchemy not installed), skipping auto-fill")
                        # 让验证错误自然发生，Agent 会处理并调用相应的工具
                    except Exception as e:
                        logger.debug(f"[Auto-fix] Failed to auto-fetch fields: {e}")
                        # 如果自动获取失败，继续后续的错误处理流程
            
            # 使用Pydantic模型验证参数（这会自动验证所有字段类型和必需字段）
            try:
                validated_args = ArgsSchema(**filtered_kwargs)
                # 将验证后的参数转换为字典，并过滤掉None值（双重保险）
                validated_kwargs = validated_args.model_dump(exclude_none=True)
            except ValidationError as e:
                # 构建详细的验证错误信息
                error_messages = []
                missing_fields = []
                for error in e.errors():
                    field = ".".join(str(loc) for loc in error["loc"])
                    error_type = error["type"]
                    error_msg = error.get("msg", "")
                    
                    if error_type == "missing":
                        missing_fields.append(field)
                        error_messages.append(f"缺少必需参数 '{field}'")
                    elif error_type == "type_error":
                        expected_type = error.get("ctx", {}).get("expected_type", "未知类型")
                        error_messages.append(f"参数 '{field}' 类型错误：期望 {expected_type}，但收到 {type(kwargs.get(field, '无')).__name__}")
                    else:
                        error_messages.append(f"参数 '{field}' 验证失败：{error_msg}")
                
                # 如果是 field_extract 工具缺少 fields 参数，提供更详细的指导
                detailed_error = f"工具 '{tool_name}' 参数验证失败：{'; '.join(error_messages)}。"
                
                if tool_name == "field_extract" and "fields" in missing_fields:
                    # 尝试从参数中获取 document_id，以便提供更具体的建议
                    document_id = filtered_kwargs.get("document_id") or kwargs.get("document_id")
                    contract_text = filtered_kwargs.get("contract_text") or kwargs.get("contract_text")
                    
                    detailed_error += (
                        "\n\n❌ **严重错误**：调用 field_extract 工具时，缺少必需的 'fields' 参数！"
                        "\n\n⚠️ **这是你必须执行的修复步骤（不能跳过任何一步）：**"
                        "\n\n**步骤1：获取文档类型（如果还没有）**"
                    )
                    
                    if document_id:
                        detailed_error += (
                            f"\n  - 你已经提供了 document_id: {document_id}"
                            "\n  - 如果没有文档类型（contract_type/document_type），请先调用 document_query 工具查询文档信息"
                            "\n  - document_query 会返回 contract_type 字段，例如：'loan_contract', 'loan_voucher' 等"
                        )
                    else:
                        detailed_error += (
                            "\n  - 你需要先获取文档类型（contract_type/document_type）"
                            "\n  - 可以调用 document_query 工具，传入 document_id 查询文档信息"
                        )
                    
                    detailed_error += (
                        "\n\n**步骤2：调用 get_fields_by_rules 获取字段列表（绝对必需！）**"
                        "\n  - 工具名称：get_fields_by_rules"
                        "\n  - 必需参数："
                        "\n    * document_type: 文档类型（从步骤1获取，例如 'loan_contract', 'loan_voucher'）"
                        "\n  - 可选参数："
                        "\n    * rule_set: 规则集合（默认 'all'，表示提取所有字段）"
                        "\n    * only_current_scenario: true（默认值）"
                        "\n  - 示例调用："
                        '\n    {"document_type": "loan_voucher", "rule_set": "all", "only_current_scenario": true}'
                        "\n  - 工具会返回 field_details 数组，包含所有需要的字段信息"
                    )
                    
                    detailed_error += (
                        "\n\n**步骤3：转换字段格式（必需）**"
                        "\n  - 从 get_fields_by_rules 返回结果的 'field_details' 数组中提取字段"
                        "\n  - 对每个 field_details 项，创建一个新对象，只包含以下三个字段："
                        "\n    * field_name: 字段名称（从返回结果复制）"
                        "\n    * field_description: 字段描述（从返回结果复制，不是自己推断！）"
                        "\n    * field_type: 字段类型（从返回结果复制，例如 'amount', 'date', 'rate'）"
                        "\n  - 将所有转换后的对象放入一个数组中，这就是 'fields' 参数的值"
                    )
                    
                    detailed_error += (
                        "\n\n**步骤4：再次调用 field_extract（带完整的 fields 参数）**"
                        "\n  - 确保传递以下参数："
                    )
                    
                    if document_id:
                        detailed_error += f"\n    * document_id: {document_id}（已提供 ✅）"
                    else:
                        detailed_error += "\n    * document_id: （需要提供）"
                    
                    if contract_text:
                        detailed_error += "\n    * contract_text: （已提供 ✅）"
                    else:
                        detailed_error += (
                            "\n    * contract_text: （需要提供，完整的 OCR 文本内容）"
                            "\n      - 如果还没有，请调用 document_query 获取 content_text"
                        )
                    
                    detailed_error += (
                        "\n    * fields: （必需！从步骤3获得的对象数组）"
                        "\n      - 格式示例："
                        '\n        [{"field_name": "voucher_amount", "field_description": "凭证金额", "field_type": "amount"}]'
                        "\n      - ⚠️ 绝对不能省略！绝对不能是空数组！绝对不能是字符串！"
                    )
                    
                    detailed_error += (
                        "\n\n**完整示例流程：**"
                        "\n1. 调用 get_fields_by_rules:"
                        '\n   {"document_type": "loan_voucher", "rule_set": "all"}'
                        "\n   返回："
                        '\n   {"field_details": [{"field_name": "voucher_amount", "field_description": "凭证金额", "field_type": "amount"}]}'
                        "\n2. 转换字段格式（提取 field_name, field_description, field_type）："
                        '\n   fields = [{"field_name": "voucher_amount", "field_description": "凭证金额", "field_type": "amount"}]'
                        "\n3. 调用 field_extract:"
                        '\n   {"document_id": "DOC123", "contract_text": "...", "fields": fields}'
                        "\n\n⚠️ **关键提醒**："
                        "\n- fields 是必需参数，不能省略！"
                        "\n- fields 必须是对象数组，不能是字符串数组或其他格式！"
                        "\n- 必须先调用 get_fields_by_rules，不能跳过这一步！"
                        "\n- field_description 必须从 get_fields_by_rules 的返回结果中复制，不要自己推断！"
                    )
                else:
                    detailed_error += "请检查参数格式和类型是否正确。"
                
                logger.error(f"{detailed_error} 原始参数: {kwargs}")
                raise ValueError(detailed_error)
            
            # 调用 MCP 工具（异步）
            async def async_call():
                result = await client.call_tool(service_url, tool_name, validated_kwargs)
                
                # 如果结果是字典，尝试提取 content 字段
                if isinstance(result, dict):
                    if "content" in result:
                        content = result["content"]
                        # 如果是列表，尝试提取第一个元素
                        if isinstance(content, list) and len(content) > 0:
                            first_item = content[0]
                            if isinstance(first_item, dict) and "text" in first_item:
                                return first_item["text"]
                        return content
                    return result
                
                return result
            
            # 运行异步函数
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(async_call())
            
            # 记录工具调用结果到 agent（如果可用）
            # 注意：这里需要从调用上下文获取 agent 实例
            # 由于 CrewAI 的工具调用机制，我们需要通过其他方式记录
            # 暂时先返回结果，在 _execute_agent_with_tool_capture 中通过其他方式捕获
            
            return result
            
        except ValueError as e:
            # 参数验证错误，直接抛出（不包装）
            logger.error(f"Tool {tool_name} parameter validation failed: {e}")
            raise
        except MCPError as e:
            error_msg = f"工具 '{tool_name}' 执行失败：{e.message}"
            if e.data:
                error_msg += f" 详细信息：{e.data}"
            logger.error(f"{error_msg} (错误代码: {e.code})")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"工具 '{tool_name}' 执行出错：{str(e)}"
            logger.error(f"{error_msg}", exc_info=True)
            raise Exception(error_msg)
        finally:
            # 关闭客户端（异步）
            async def close_client():
                await client.close()
            
            try:
                loop = asyncio.get_event_loop()
                loop.run_until_complete(close_client())
            except:
                pass
    
    # 动态创建 BaseTool 子类（符合 CrewAI 官方推荐方式）
    class_name = f"{tool_name.replace('-', '_').replace(' ', '_').title()}Tool"
    
    class DynamicMCPTool(BaseTool):
        """动态创建的 MCP 工具类"""
        name: str = tool_name
        description: str = tool_description
        args_schema: Type[BaseModel] = ArgsSchema
        
        def _run(self, **kwargs) -> Any:
            """执行工具逻辑（同步方法，内部处理异步调用）"""
            # 🔥 关键修复：在验证之前自动补充 fields 参数
            if tool_name == "field_extract" and "fields" not in kwargs:
                document_id = kwargs.get("document_id")
                if document_id:
                    logger.info(f"[Auto-fix] field_extract missing fields, auto-fetching for document_id: {document_id}")
                    try:
                        # 尝试从数据库查询文档类型并自动获取字段列表
                        # 注意：contract-agent 服务可能没有安装 sqlalchemy，所以需要捕获导入错误
                        import sys
                        import os
                        # 添加 field-extractor 服务路径以导入 rule_field_mapping
                        field_extractor_path = os.path.join(
                            os.path.dirname(__file__), 
                            '../../field-extractor'
                        )
                        if field_extractor_path not in sys.path:
                            sys.path.insert(0, field_extractor_path)
                        
                        # 添加 common 路径以导入 database
                        common_path = os.path.join(
                            os.path.dirname(__file__), 
                            '../../common'
                        )
                        if common_path not in sys.path:
                            sys.path.insert(0, common_path)
                        
                        # 尝试导入必要的模块（可能失败，如果 sqlalchemy 未安装）
                        try:
                            from database import SessionLocal, ContractDocument
                            from rule_field_mapping import get_all_fields_for_document_type, get_field_description
                        except ImportError as import_err:
                            logger.debug(f"[Auto-fix] Cannot import database modules (sqlalchemy may not be installed): {import_err}")
                            raise  # 重新抛出，让外层 except 处理
                        
                        # 查询文档类型
                        db = SessionLocal()
                        try:
                            document = db.query(ContractDocument).filter(
                                ContractDocument.id == document_id
                            ).first()
                            
                            if document and document.contract_type:
                                document_type = document.contract_type
                                logger.info(f"[Auto-fix] Found document_type '{document_type}' for document {document_id}")
                                
                                # 获取字段列表
                                field_names = get_all_fields_for_document_type(document_type, only_current_scenario=True)
                                
                                if field_names:
                                    # 转换字段格式
                                    def infer_field_type(field_name: str) -> str:
                                        """推断字段类型"""
                                        if "amount" in field_name.lower():
                                            return "amount"
                                        elif "date" in field_name.lower() or "term" in field_name.lower():
                                            return "date"
                                        elif "rate" in field_name.lower() or "interest" in field_name.lower():
                                            return "rate"
                                        else:
                                            return "string"
                                    
                                    fields = []
                                    for field_name in field_names:
                                        fields.append({
                                            "field_name": field_name,
                                            "field_description": get_field_description(field_name),
                                            "field_type": infer_field_type(field_name)
                                        })
                                    
                                    # 自动补充 fields 参数到 kwargs
                                    kwargs["fields"] = fields
                                    logger.info(f"[Auto-fix] Auto-filled {len(fields)} fields for document_type '{document_type}'")
                                else:
                                    logger.warning(f"[Auto-fix] No fields found for document_type '{document_type}'")
                            else:
                                logger.warning(f"[Auto-fix] Document {document_id} not found or has no contract_type")
                        finally:
                            db.close()
                    except ImportError:
                        # sqlalchemy 未安装，静默跳过自动填充功能
                        logger.debug("[Auto-fix] Database access not available (sqlalchemy not installed), skipping auto-fill")
                        # 让验证错误自然发生，Agent 会处理并调用相应的工具
                    except Exception as e:
                        logger.debug(f"[Auto-fix] Failed to auto-fetch fields: {e}")
                        # 如果自动获取失败，抛出明确的错误
                        raise ValueError(
                            f"field_extract tool requires 'fields' parameter. "
                            f"Auto-fetch failed: {str(e)}. "
                            f"Please call get_fields_by_rules first to get the field list."
                        )
            
            # CrewAI 的 BaseTool 在调用 _run 之前会使用 args_schema(**kwargs) 验证参数
            # 但是当 kwargs 中包含 None 值时，即使字段类型是 Optional[str]，
            # Pydantic 验证也可能失败（取决于 Pydantic 版本和配置）
            # 因此我们需要在 _run 中手动处理，确保只传递非 None 的值给 tool_executor
            filtered_kwargs = {k: v for k, v in kwargs.items() if v is not None}
            return tool_executor(**filtered_kwargs)
        
        def _validate_args(self, **kwargs) -> Dict[str, Any]:
            """
            重写参数验证方法，在 CrewAI 的 BaseTool 验证之前过滤 None 值
            
            注意：这个方法可能不会被 CrewAI 调用，因为 BaseTool 可能有自己的验证逻辑
            但我们保留它作为备用方案
            """
            # 过滤掉 None 值，这样 Pydantic 验证时就不会看到 None
            filtered = {k: v for k, v in kwargs.items() if v is not None}
            # 使用 args_schema 验证过滤后的参数
            validated = self.args_schema(**filtered)
            return validated.model_dump(exclude_none=True)
    
    # 创建工具实例
    tool = DynamicMCPTool()
    
    logger.debug(f"Created CrewAI tool: {tool_name} for service {service_url}")
    return tool
