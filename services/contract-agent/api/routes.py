"""
API 路由定义
"""
import logging
import uuid
import asyncio
import base64
import re
import time
import json
from typing import AsyncGenerator, Optional, Any, Dict, List
from io import BytesIO
from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse
# 使用高性能 HTTP 客户端
from utils.http_client import http_handler
# 性能监控
from utils.performance_monitor import (
    record_request_start, record_request_end, record_metric,
    get_performance_report
)
# 流式 Agent 处理
from utils.streaming_agent import process_agent_with_streaming, StreamEventType
from utils.sse_streaming import get_sse_optimizer
from api.models import ChatRequest, ChatResponse, SSEMessage, FileInfo
from agent import get_agent
from mcp.registry import get_registry
from crewai import Task, Crew
from crewai import Agent
from config import settings

logger = logging.getLogger(__name__)


def sanitize_data_for_json(data: Any) -> Any:
    """将任意对象转换为可 JSON 序列化的数据结构。"""
    if isinstance(data, dict):
        return {str(key): sanitize_data_for_json(value) for key, value in data.items()}
    if isinstance(data, list):
        return [sanitize_data_for_json(item) for item in data]
    if isinstance(data, tuple):
        return [sanitize_data_for_json(item) for item in data]
    if isinstance(data, (str, int, float, bool)) or data is None:
        return data
    try:
        json.dumps(data)
        return data
    except (TypeError, ValueError):
        return str(data)


def extract_thinking_steps_from_text(text: str) -> List[str]:
    """从 Agent 的原始输出中提取思考步骤。"""
    if not text:
        return []
    
    steps: List[str] = []
    current_step: List[str] = []
    
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        
        if stripped.startswith("Thought:"):
            if current_step:
                steps.append("\n".join(current_step).strip())
                current_step.clear()
            current_step.append(stripped[len("Thought:"):].strip())
        elif stripped.startswith(("Action:", "Observation:", "Final Answer:", "Answer:")):
            if current_step:
                steps.append("\n".join(current_step).strip())
                current_step.clear()
        else:
            if current_step:
                current_step.append(stripped)
    
    if current_step:
        steps.append("\n".join(current_step).strip())
    
    return [step for step in steps if step]


def normalize_file_info(file_item) -> FileInfo:
    """
    将文件信息标准化为 FileInfo 对象
    
    参数:
        file_item: 可能是 FileInfo 对象或字典
        
    返回:
        FileInfo 对象
    """
    if isinstance(file_item, FileInfo):
        return file_item
    elif isinstance(file_item, dict):
        return FileInfo(**file_item)
    else:
        raise ValueError(f"不支持的文件信息类型: {type(file_item)}")

router = APIRouter(prefix="/api", tags=["chat"])

# 使用高性能会话管理器
from utils.session_manager import session_manager
# 导入智能上下文构建器和建议引擎
from utils.context_builder import context_builder
from utils.intent_analyzer import intent_analyzer
from utils.suggestion_engine import suggestion_engine

# 正在执行的任务（防止重复执行）
executing_tasks: dict[str, bool] = {}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    发送聊天消息

    Returns:
        ChatResponse with SSE URL
    """
    # 记录请求开始
    request_id = record_request_start("chat", "POST", "/chat")

    try:
        # 记录收到的conversation_id（用于调试）
        if request.conversation_id:
            logger.info(f"[会话管理] 收到conversation_id: {request.conversation_id}")
        else:
            logger.warning(f"[会话管理] 未收到conversation_id，将生成新的UUID")
        
        # 生成会话 ID 和消息 ID
        conversation_id = request.conversation_id or str(uuid.uuid4())
        message_id = str(uuid.uuid4())
        
        # 记录最终使用的conversation_id
        if request.conversation_id:
            logger.info(f"[会话管理] 使用提供的conversation_id: {conversation_id}")
        else:
            logger.info(f"[会话管理] 生成新的conversation_id: {conversation_id}")
        
        # 创建或获取会话
        session_data = await session_manager.get_session(conversation_id)
        if session_data is None:
            logger.info(f"[会话管理] 创建新会话: {conversation_id}")
            await session_manager.create_session(conversation_id)
        else:
            logger.info(f"[会话管理] 使用现有会话: {conversation_id}，已有 {len(session_data.get('messages', []))} 条消息")
        
        # 添加用户消息
        user_message = {
            "id": message_id,
            "role": "user",
            "content": request.message,
            "files": request.files,
            "timestamp": time.time()
        }
        await session_manager.add_message(conversation_id, user_message)
        
        # 生成 SSE URL
        sse_url = f"/api/chat/stream?conversation_id={conversation_id}&message_id={message_id}"
        
        # 记录请求成功
        record_request_end(request_id, 200)

        # 记录自定义指标
        record_metric("chat_requests", 1, "count", {"status": "success"})

        return ChatResponse(
            conversation_id=conversation_id,
            message_id=message_id,
            sse_url=sse_url
        )

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}", exc_info=True)

        # 记录请求失败
        record_request_end(request_id, 500, str(e))

        # 记录错误指标
        record_metric("chat_requests", 1, "count", {"status": "error"})

        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance/metrics")
async def get_performance_metrics():
    """
    获取性能指标

    Returns:
        性能指标数据
    """
    try:
        # 记录请求开始
        request_id = record_request_start("metrics", "GET", "/performance/metrics")

        # 获取性能报告
        report = await get_performance_report()

        # 记录请求成功
        record_request_end(request_id, 200)

        return {
            "status": "success",
            "data": report,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/stream")
async def chat_stream(conversation_id: str, message_id: str):
    """
    SSE 流式响应
    
    Args:
        conversation_id: 会话 ID
        message_id: 消息 ID
    """
    async def event_generator() -> AsyncGenerator[str, None]:
        """生成 SSE 事件"""
        try:
            # 检查是否已经在执行这个任务
            if message_id in executing_tasks and executing_tasks[message_id]:
                logger.warning(f"Task {message_id} is already executing, skipping duplicate request")
                yield f"data: {SSEMessage(type='error', error='Task is already executing', message_id=message_id).model_dump_json()}\n\n"
                return
            
            # 标记任务为执行中
            executing_tasks[message_id] = True
            
            try:
                # 获取用户消息
                user_message = None
                session_data = await session_manager.get_session(conversation_id)
                if session_data:
                    for msg in session_data["messages"]:
                        if msg["id"] == message_id:
                            user_message = msg
                            break
                
                if not user_message:
                    yield f"data: {SSEMessage(type='error', error='Message not found', message_id=message_id).model_dump_json()}\n\n"
                    return
                
                # 处理文件上传（如果有文件）和业务编号智能匹配
                uploaded_documents = []
                business_id = None
                
                # 先尝试从消息中提取业务编号
                message_text = user_message["content"] or ""
                patterns = [
                    r'业务编号[：:]\s*([A-Z0-9_]+)',
                    r'business_id[：:]\s*([A-Z0-9_]+)',
                    r'业务编号[：:]\s*([^\s]+)',
                    r'(BIZ\d+|TEST_DOC_\d+)',  # 匹配常见的业务编号格式
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, message_text, re.IGNORECASE)
                    if match:
                        business_id = match.group(1).strip()
                        break
                
                # 如果没有找到业务编号，尝试从文档中获取，或者智能提示用户
                if not business_id:
                    # 先检查是否有已上传的文档，文档中可能包含业务编号
                    if user_message.get("files"):
                        for file_item in user_message.get("files", []):
                            file_info = normalize_file_info(file_item)
                            if file_info.documentInfo:
                                doc_business_id = file_info.documentInfo.get("business_id", "")
                                if doc_business_id:
                                    business_id = doc_business_id
                                    logger.info(f"[智能匹配] 从文档信息中获取业务编号: {business_id}")
                                    break
                    
                    # 如果还是没有业务编号，提供友好的提示（不强制要求，允许Agent继续处理）
                    if not business_id:
                        try:
                            response = await http_handler.get(f"{settings.MOCK_DATA_SOURCES_URL}/api/credit-system/list_business_ids")
                            if response.status_code == 200:
                                result = response.json()
                                available_ids = result.get("data", {}).get("business_ids", [])
                                if available_ids:
                                    # 智能选择：如果有可用的业务编号，自动使用第一个
                                    business_id = available_ids[0]
                                    logger.info(f"[智能匹配] 自动使用可用业务编号: {business_id}")
                                    # 友好地告知用户
                                    content = f'💡 我注意到您没有指定业务编号，已自动使用：**{business_id}**\n\n如果您需要使用其他业务编号，请在消息中明确指定，例如："业务编号: BIZ2024001"。\n\n可用的业务编号包括: {", ".join(available_ids)}\n\n'
                                    yield f"data: {SSEMessage(type='text', content=content, message_id=message_id).model_dump_json()}\n\n"
                        except Exception as e:
                            logger.warning(f"获取可用业务编号列表失败: {e}，继续处理")
                            # 不阻塞流程，允许Agent继续处理
                else:
                    # 验证业务编号是否存在
                    try:
                        response = await http_handler.get(
                            f"{settings.MOCK_DATA_SOURCES_URL}/api/credit-system/check_business_id",
                            params={"business_id": business_id}
                        )
                        if response.status_code == 200:
                                result = response.json()
                                exists = result.get("data", {}).get("exists", False)
                                if not exists:
                                    available_ids = result.get("data", {}).get("available_business_ids", [])
                                    if available_ids:
                                        available_ids_str = ", ".join(available_ids)
                                        content = f'⚠️ 业务编号 {business_id} 不存在。\n\n可用的业务编号包括: {available_ids_str}\n\n请使用正确的业务编号，例如："业务编号: BIZ2024001"。\n\n'
                                        yield f"data: {SSEMessage(type='text', content=content, message_id=message_id).model_dump_json()}\n\n"
                                        yield f"data: {SSEMessage(type='error', error=f'业务编号 {business_id} 不存在', message_id=message_id).model_dump_json()}\n\n"
                                        return
                                    else:
                                        logger.warning(f"业务编号 {business_id} 不存在，且没有可用的业务编号")
                                        content = f'⚠️ 业务编号 {business_id} 不存在，且没有可用的预置业务编号。请提供有效的业务编号。\n\n'
                                        yield f"data: {SSEMessage(type='text', content=content, message_id=message_id).model_dump_json()}\n\n"
                                        yield f"data: {SSEMessage(type='error', error=f'业务编号 {business_id} 不存在', message_id=message_id).model_dump_json()}\n\n"
                                        return
                    except Exception as e:
                        logger.error(f"验证业务编号失败: {e}")
                        # 继续使用用户提供的业务编号，但记录警告
                        logger.warning(f"无法验证业务编号 {business_id}，继续使用")
                
                # 注意：文件现在通过前端直接上传到 document-ingestor，不需要在这里检查业务编号
                
                # 处理已上传的文件（文件现在通过前端直接上传到 document-ingestor）
                if user_message.get("files"):
                    # 处理每个文件
                    for file_item in user_message["files"]:
                        # 标准化文件信息为 FileInfo 对象
                        file_info = normalize_file_info(file_item)
                        
                        # 检查文件是否已经上传（有 documentId）
                        if file_info.documentId:
                            # 文件已经通过前端上传，直接使用文档ID
                            document_info = file_info.documentInfo or {}
                            doc_business_id = document_info.get("business_id", "")
                            
                            # 处理业务编号逻辑：
                            # 1. 如果文档有业务编号且有效（非空），使用文档的业务编号
                            # 2. 如果文档没有业务编号（空字符串），但用户消息中有业务编号，优先使用用户消息中的
                            # 3. 如果都没有，保持为空，Agent会在后续对话中要求用户提供
                            if doc_business_id and doc_business_id.strip():
                                # 文档已有业务编号
                                if not business_id:
                                    business_id = doc_business_id
                                    logger.info(f"[智能匹配] 从文档 {file_info.name} 中获取业务编号: {business_id}")
                            elif business_id:
                                # 文档没有业务编号，但用户消息中有，需要在后续更新文档
                                logger.info(f"[业务编号] 文档 {file_info.documentId} 暂无业务编号，将从用户消息中获取: {business_id}")
                            else:
                                # 都没有业务编号，标记为需要用户提供
                                logger.info(f"[业务编号] 文档 {file_info.documentId} 需要用户提供业务编号")
                            
                            uploaded_documents.append({
                                "document_id": file_info.documentId,
                                "business_id": doc_business_id or business_id or "",
                                "filename": file_info.name,
                                "status": document_info.get("status", "completed"),
                                "ocr_confidence": document_info.get("ocr_confidence"),
                                "needs_business_id": not (doc_business_id and doc_business_id.strip()),  # 标记是否需要业务编号
                                # 保存OCR内容，如果document-ingestor返回了的话
                                "content_text": document_info.get("content_text") or document_info.get("ocr_text") or document_info.get("markdown"),
                                "contract_type": document_info.get("contract_type")
                            })
                            logger.info(f"[文件处理] 文件已上传: {file_info.name} -> {file_info.documentId}, 业务编号: {doc_business_id or business_id or '待提供'}")
                        else:
                            # 文件没有 documentId，说明上传失败或未完成
                            logger.warning(f"[文件处理] 文件 {file_info.name} 没有 documentId，可能上传失败")
                            # 不添加到 uploaded_documents，但继续处理其他文件
                
                # 更新用户消息，添加上传的文档信息和业务编号
                if uploaded_documents:
                    if "uploaded_documents" not in user_message:
                        user_message["uploaded_documents"] = []
                    user_message["uploaded_documents"].extend(uploaded_documents)
                
                # 保存业务编号到用户消息中
                if business_id:
                    user_message["business_id"] = business_id
                
                # 获取 SSE 流式优化器
                sse_optimizer = get_sse_optimizer()

                # 获取 Agent
                agent = await get_agent()

                # 获取对话历史和用户偏好
                conversation_history = []
                user_preferences = None
                if session_data:
                    conversation_history = session_data.get("messages", [])[:-1]  # 排除当前消息
                    user_preferences = session_data.get("preferences")
                
                # 构建智能上下文
                context = context_builder.build_context(
                    conversation_history=conversation_history,
                    current_message=user_message,
                    user_preferences=user_preferences
                )
                
                # 分析用户意图
                intent_result = intent_analyzer.analyze(
                    user_message=user_message.get("content", ""),
                    conversation_history=conversation_history,
                    context=context
                )
                
                # 生成智能建议
                suggestions = suggestion_engine.generate_suggestions(
                    context=context,
                    user_preferences=user_preferences,
                    intent_analysis=intent_result
                )
                
                # 构建用户输入（更人性化的格式）
                user_input = user_message["content"] or ""
                
                # 注入上下文信息
                context_text = context_builder.format_context_for_agent(context)
                if context_text:
                    user_input = f"{context_text}\n\n---\n\n{user_input}"
                
                # 注入智能建议
                if suggestions:
                    suggestions_text = suggestion_engine.format_suggestions_for_agent(suggestions)
                    if suggestions_text:
                        user_input = f"{user_input}\n\n---\n\n{suggestions_text}"

                # 处理业务编号信息
                # 检查是否有文档需要业务编号
                needs_biz_id_docs = [doc for doc in uploaded_documents if doc.get("needs_business_id", False)]
                
                if business_id:
                    # 用户提供了业务编号，添加到上下文
                    user_input += f"\n\n💼 **业务编号**: {business_id}"
                    
                    # 如果有文档需要业务编号，提示Agent更新文档
                    if needs_biz_id_docs:
                        doc_ids = [doc["document_id"] for doc in needs_biz_id_docs]
                        user_input += f"\n\n⚠️ **重要提示**: 以下文档需要更新业务编号为 **{business_id}**: {', '.join(doc_ids[:3])}"
                        user_input += "\n请确保这些文档的业务编号已正确关联。"
                elif needs_biz_id_docs:
                    # 有文档但没有业务编号，要求用户提供
                    doc_count = len(needs_biz_id_docs)
                    doc_list = ', '.join([doc["document_id"] for doc in needs_biz_id_docs[:3]])
                    user_input += f"\n\n⚠️ **需要业务编号**: 检测到 {doc_count} 个文档（{doc_list}）尚未关联业务编号。"
                    user_input += "\n请用户提供业务编号（格式：BIZ2024****），以便进行后续的字段提取和规则校验。"
                    user_input += "\n提示用户：可以在消息中直接提供，例如：'业务编号: BIZ2024001'"

                # 如果有已上传的文档，以清晰友好的方式展示
                if uploaded_documents:
                    # 区分已处理和正在处理的文档
                    # 改进判断逻辑：如果有documentId且status为"completed"，即使没有ocr_confidence也认为是已处理
                    processed_docs = [
                        d for d in uploaded_documents 
                        if d.get("document_id") and d.get("status") == "completed"
                    ]
                    unprocessed_docs = [
                        d for d in uploaded_documents 
                        if not (d.get("document_id") and d.get("status") == "completed")
                    ]
                    
                    if processed_docs:
                        user_input += "\n\n📄 **已上传并处理完成的文档**:"
                        for doc in processed_docs:
                            ocr_conf = doc.get("ocr_confidence", 0)
                            doc_business_id = doc.get("business_id", business_id or "未指定")
                            contract_type = doc.get("contract_type", "未知")
                            user_input += f"\n  ✓ {doc['filename']} (文档ID: {doc['document_id']}, 业务编号: {doc_business_id}, 类型: {contract_type}, OCR置信度: {ocr_conf:.2f})"
                            
                            # 如果文档有OCR内容，直接传递给Agent，这样Agent就可以直接提取字段，无需先调用document_query
                            content_text = doc.get("content_text")
                            if content_text:
                                # 使用更清晰的格式，方便Agent提取
                                user_input += f"\n\n📝 **文档内容（{doc['filename']}）**:\n"
                                user_input += f"**文档类型**: {contract_type}\n"
                                user_input += f"**文档ID**: {doc['document_id']}\n"
                                user_input += f"**合同文本内容（contract_text）**:\n```\n{content_text[:5000]}\n```\n"
                                if len(content_text) > 5000:
                                    user_input += f"\n⚠️ 注意：内容已截断（显示前5000字符），完整内容长度: {len(content_text)} 字符。如需完整内容，请通过document_query工具查询。"
                                user_input += f"\n\n💡 **重要提示**：要提取字段，必须先调用 get_fields_by_rules 获取字段列表（传入 document_type={contract_type}），然后使用返回的字段列表调用 field_extract。"
                    
                    if unprocessed_docs:
                        user_input += "\n\n⏳ **正在处理的文档**:"
                        for doc in unprocessed_docs:
                            status_text = "处理中" if doc.get("status") == "uploaded" else doc.get("status", "未知")
                            doc_business_id = doc.get("business_id", business_id or "未指定")
                            user_input += f"\n  ⏸ {doc['filename']} (文档ID: {doc['document_id']}, 业务编号: {doc_business_id}, 状态: {status_text})"
                    
                    # 智能提示：如果有处理完成的文档，建议下一步操作
                    if processed_docs and not user_input.strip().endswith("?"):
                        user_input += "\n\n💡 提示：文档已处理完成，我可以帮您提取关键字段或执行规则校验。"
                
                # 如果有文件但都没有成功上传，友好地提示
                if user_message.get("files") and not uploaded_documents:
                    user_input += "\n\n⚠️ **注意**：文件上传失败或处理未完成，请重新上传文件或稍后重试。"

                # 开始流式输出
                # 1. 发送思考开始提示（不再发送硬编码的5步）
                yield f"data: {SSEMessage(type='thinking', content='🤔 正在分析您的请求...', message_id=message_id).model_dump_json()}\n\n"

                # 2. 执行实际的 Agent 并捕获工具调用
                try:
                    # 执行 Agent 并捕获工具调用结果和思考步骤
                    import time as time_module
                    agent_start_time = time_module.time()
                    logger.info(f"[性能监控] 开始执行 Agent，message_id: {message_id}, conversation_id: {conversation_id}")
                    result_text, tool_calls_list, real_thinking_steps = await _execute_agent_with_tool_capture(agent, user_input)
                    agent_end_time = time_module.time()
                    agent_duration = agent_end_time - agent_start_time
                    logger.info(f"[性能监控] Agent 执行完成，耗时: {agent_duration:.2f}秒，思考步骤数: {len(real_thinking_steps)}, 工具调用数: {len(tool_calls_list)}")
                    
                    # 3. 流式输出真实的工具调用结果
                    if tool_calls_list:
                        for tool_call in tool_calls_list:
                            tool_name = tool_call.get("tool_name", "unknown")
                            tool_input = tool_call.get("tool_args", {})
                            tool_output = tool_call.get("result", "")
                            
                            # 发送工具调用开始事件
                            yield f"data: {SSEMessage(
                                type='tool_call_start',
                                tool_name=tool_name,
                                tool_input=sanitize_data_for_json(tool_input),
                                message_id=message_id
                            ).model_dump_json()}\n\n"
                            
                            # 发送工具调用结果事件
                            if isinstance(tool_output, (dict, list)):
                                output_preview = json.dumps(tool_output, ensure_ascii=False)
                            else:
                                output_preview = str(tool_output)
                            if len(output_preview) > 500:
                                output_preview = output_preview[:500] + "... (输出已截断)"
                            
                            yield f"data: {SSEMessage(
                                type='tool_call_result',
                                tool_name=tool_name,
                                tool_input=sanitize_data_for_json(tool_input),
                                tool_result={"output": output_preview},
                                message_id=message_id
                            ).model_dump_json()}\n\n"
                            
                            # 发送工具调用结束事件
                            yield f"data: {SSEMessage(
                                type='tool_call_end',
                                tool_name=tool_name,
                                message_id=message_id
                            ).model_dump_json()}\n\n"

                    # 4. 流式输出最终响应
                    default_response = "抱歉，我暂时无法处理您的请求。请稍后重试或联系管理员。"
                    final_content = result_text or default_response
                    
                    if result_text:
                        async for sse_data in sse_optimizer.stream_response(result_text, message_id):
                            yield sse_data
                    else:
                        # 如果没有结果，发送默认响应
                        async for sse_data in sse_optimizer.stream_response(default_response, message_id):
                            yield sse_data
                    
                    # 发送完成消息（确保数据正确传递）
                    logger.info(f"发送完成消息，思考步骤数: {len(real_thinking_steps) if real_thinking_steps else 0}, 工具调用数: {len(tool_calls_list)}")
                    
                    complete_message = SSEMessage(
                        type='message_complete',
                        content=final_content,
                        thinking_steps=real_thinking_steps if real_thinking_steps else None,
                        tool_calls=tool_calls_list if tool_calls_list else None,
                        message_id=message_id
                    )
                    
                    # 记录实际发送的数据用于调试
                    logger.debug(f"完成消息数据: thinking_steps={complete_message.thinking_steps}, tool_calls={complete_message.tool_calls}")
                    
                    yield f"data: {complete_message.model_dump_json()}\n\n"
                    
                    # 保存 AI 响应
                    assistant_message = {
                        "id": str(uuid.uuid4()),
                        "role": "assistant",
                        "content": final_content,
                        "timestamp": time.time()
                    }
                    await session_manager.add_message(conversation_id, assistant_message)
                    
                    logger.info(f"Stream completed for message {message_id}, content length: {len(final_content)}")
                    
                except Exception as e:
                    logger.error(f"Error executing agent: {e}", exc_info=True)
                    # 提取更详细的错误信息
                    error_message = str(e)
                    if "Invalid response from LLM call" in error_message:
                        error_message = (
                            "LLM 调用失败：返回了空响应。可能的原因：\n"
                            "1. API Key 无效或已过期\n"
                            "2. API 配额已用完或余额不足\n"
                            "3. 网络连接问题\n"
                            "4. 模型名称或配置错误\n"
                            f"原始错误: {error_message}"
                        )
                    yield f"data: {SSEMessage(type='error', error=error_message, message_id=message_id).model_dump_json()}\n\n"
                    
                    # 提取可能存在的工具调用结果
                    fallback_tool_calls: List[Dict[str, Any]] = []
                    all_tool_results = getattr(agent, "tools_results", [])
                    if isinstance(all_tool_results, list):
                        # 如果没有 baseline_tool_count，就使用所有工具结果
                        new_tool_results = all_tool_results
                    else:
                        new_tool_results = []
                    
                    try:
                        agent.tools_results = []  # type: ignore[attr-defined]
                    except Exception:
                        pass
                    
                    for entry in new_tool_results:
                        tool_name = entry.get("tool_name", "unknown")
                        tool_input = sanitize_data_for_json(entry.get("tool_args", {}))
                        tool_output_value = sanitize_data_for_json(entry.get("result", ""))
                        
                        if isinstance(tool_output_value, (dict, list)):
                            output_preview = json.dumps(tool_output_value, ensure_ascii=False)
                        else:
                            output_preview = str(tool_output_value)
                        if len(output_preview) > 1000:
                            output_preview = output_preview[:1000] + "... (输出已截断)"
                        
                        start_event = SSEMessage(
                            type='tool_call_start',
                            tool_name=tool_name,
                            tool_input=tool_input,
                            message_id=message_id
                        )
                        yield f"data: {start_event.model_dump_json()}\n\n"
                        
                        result_event = SSEMessage(
                            type='tool_call_result',
                            tool_name=tool_name,
                            tool_input=tool_input,
                            tool_result={"output": output_preview},
                            message_id=message_id
                        )
                        yield f"data: {result_event.model_dump_json()}\n\n"
                        
                        fallback_tool_calls.append({
                            "tool_name": tool_name,
                            "input": tool_input,
                            "output": tool_output_value,
                            "status": "completed",
                            "timestamp": time.time()
                        })
                    
                    # 结束 agent 工具调用
                    yield f"data: {SSEMessage(type='tool_call_end', tool_name='agent', message_id=message_id).model_dump_json()}\n\n"
                    
                    # 构造回退文本，提示用户错误原因
                    fallback_text = (
                        "⚠️ 未能从 LLM 获取回答，已终止执行。\n\n"
                        f"错误详情：{error_message}\n\n"
                        "请检查 LLM API 的配置、可用额度或网络连接后重试。"
                    )
                    
                    yield f"data: {SSEMessage(
                        type='message_complete',
                        content=fallback_text,
                        thinking_steps=None,
                        tool_calls=fallback_tool_calls if fallback_tool_calls else None,
                        message_id=message_id
                    ).model_dump_json()}\n\n"
                    
                    fallback_message = {
                        "id": str(uuid.uuid4()),
                        "role": "assistant",
                        "content": fallback_text,
                        "timestamp": time.time()
                    }
                    await session_manager.add_message(conversation_id, fallback_message)
                    
                    return
                    
            except Exception as e:
                logger.error(f"Error in event generator: {e}", exc_info=True)
                yield f"data: {SSEMessage(type='error', error=str(e), message_id=message_id).model_dump_json()}\n\n"
            finally:
                # 清除执行标记
                executing_tasks.pop(message_id, None)

        except Exception as e:
            # 外层异常处理（捕获检查阶段的错误）
            logger.error(f"Error in outer event generator: {e}", exc_info=True)
            yield f"data: {SSEMessage(type='error', error=str(e), message_id=message_id).model_dump_json()}\n\n"
            # 确保清除执行标记
            executing_tasks.pop(message_id, None)

    return EventSourceResponse(event_generator())


@router.get("/debug/discovery")
async def debug_discovery():
    """调试端点：检查工具发现状态"""
    from mcp.discovery import discover_all_tools
    from config import MCP_SERVICES
    
    result = {
        "mcp_services": {},
        "discovered_tools": [],
        "registry_tools": []
    }
    
    # 检查配置的 MCP 服务
    for name, config in MCP_SERVICES.items():
        result["mcp_services"][name] = {
            "url": config["url"],
            "name": config["name"]
        }
    
    # 尝试发现工具
    try:
        discovered = await discover_all_tools()
        result["discovered_tools"] = [
            {
                "name": tool[0].get("name", "unknown"),
                "service_url": tool[1]
            }
            for tool in discovered
        ]
    except Exception as e:
        result["discovery_error"] = str(e)
    
    # 检查注册表
    registry = get_registry()
    result["registry_tools"] = [
        {
            "name": tool.name,
            "description": tool.description
        }
        for tool in registry.get_all_tools()
    ]
    
    return result


@router.get("/tools")
async def list_tools():
    """
    列出所有可用工具（用于调试）
    如果工具还未发现，会先触发 Agent 创建（这会自动发现工具）
    """
    try:
        # 尝试创建 Agent（这会触发工具发现）
        logger.info("Agent not initialized, creating it to discover tools...")
        await get_agent()
        logger.info("Agent created, tools should be discovered now")
        
        registry = get_registry()
        tools = registry.get_all_tools()
        
        logger.info(f"Returning {len(tools)} tools from registry")

        return {
            "total": len(tools),
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description
                }
                for tool in tools
            ]
        }
    except Exception as e:
        logger.error(f"Error listing tools: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "contract-agent",
        "version": "1.0.0"
    }


async def _execute_agent_with_tool_capture(agent: Agent, user_input: str) -> tuple[str, List[Dict[str, Any]], List[str]]:
    """
    执行 Agent 并捕获工具调用信息

    Args:
        agent: CrewAI Agent 实例
        user_input: 用户输入

    Returns:
        (Agent 执行结果, 工具调用列表, 思考步骤列表)
    """
    try:
        # 使用回调处理器捕获工具调用
        from crewai_callbacks import CrewAICallbackHandler
        
        # 存储工具调用信息
        captured_tool_calls: List[Dict[str, Any]] = []
        
        def on_tool_call_handler(tool_name: str, tool_input: Dict[str, Any], tool_output: Any):
            """工具调用回调处理器"""
            if tool_output is None:
                # 工具调用开始
                captured_tool_calls.append({
                    "tool_name": tool_name,
                    "tool_args": tool_input,
                    "status": "started"
                })
            else:
                # 工具调用完成
                if captured_tool_calls:
                    last_call = captured_tool_calls[-1]
                    if last_call.get("tool_name") == tool_name and last_call.get("status") == "started":
                        last_call["result"] = tool_output
                        last_call["status"] = "completed"
        
        # 创建回调处理器
        callback_handler = CrewAICallbackHandler(
            on_tool_call=on_tool_call_handler
        )
        
        # 清空之前的工具调用结果
        if hasattr(agent, "tools_results"):
            agent.tools_results = []  # type: ignore[attr-defined]

        # 创建 Task 对象
        task = Task(
            description=user_input,
            expected_output="一个清晰的、有帮助的回答",
            agent=agent
        )

        # 创建 Crew 并执行（传入回调处理器）
        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True,
            callbacks=[callback_handler]  # 添加回调处理器
        )

        # 异步执行 Crew
        result = await crew.kickoff_async()

        # 从回调处理器提取工具调用结果
        tool_calls_list: List[Dict[str, Any]] = []
        
        logger.debug(f"回调处理器中的工具调用数: {len(callback_handler.tool_calls)}")
        logger.debug(f"回调处理器中的思考步骤数: {len(callback_handler.thinking_steps)}")
        
        # 优先使用回调处理器捕获的工具调用
        if callback_handler.tool_calls:
            logger.info(f"从回调处理器提取 {len(callback_handler.tool_calls)} 个工具调用")
            for tool_call in callback_handler.tool_calls:
                status = tool_call.get("status", "unknown")
                logger.debug(f"工具调用状态: {tool_call.get('tool_name', 'unknown')} - {status}")
                if status == "completed":
                    tool_calls_list.append({
                        "tool_name": tool_call.get("tool_name", "unknown"),
                        "tool_args": sanitize_data_for_json(tool_call.get("input", {})),
                        "result": sanitize_data_for_json(tool_call.get("output", ""))
                    })
        
        # 如果没有从回调捕获到，尝试从 agent.tools_results 获取
        if not tool_calls_list:
            logger.info("回调处理器中没有工具调用，尝试从 agent.tools_results 获取")
            if hasattr(agent, "tools_results") and isinstance(agent.tools_results, list):
                logger.info(f"agent.tools_results 中有 {len(agent.tools_results)} 个条目")
                for entry in agent.tools_results:
                    tool_call_info = {
                        "tool_name": entry.get("tool_name", "unknown"),
                        "tool_args": sanitize_data_for_json(entry.get("tool_args", {})),
                        "result": sanitize_data_for_json(entry.get("result", ""))
                    }
                    tool_calls_list.append(tool_call_info)
            else:
                logger.warn("agent.tools_results 不存在或为空")

        # 提取思考步骤（从回调处理器）
        thinking_steps: List[str] = []
        if callback_handler.thinking_steps:
            logger.info(f"从回调处理器提取 {len(callback_handler.thinking_steps)} 个思考步骤")
            thinking_steps = callback_handler.thinking_steps.copy()
        
        # 如果没有从回调捕获到思考步骤，尝试从结果中提取
        if not thinking_steps:
            logger.info("回调处理器中没有思考步骤，尝试从结果中提取")
            # 尝试从 result 对象中提取思考步骤
            if hasattr(result, 'raw') and result.raw:
                logger.debug("尝试从 result.raw 提取思考步骤")
                thinking_steps = extract_thinking_steps_from_text(str(result.raw))
            elif hasattr(result, 'tasks_output') and result.tasks_output:
                if isinstance(result.tasks_output, list) and len(result.tasks_output) > 0:
                    task_output = result.tasks_output[0]
                    if hasattr(task_output, 'output') and task_output.output:
                        logger.debug("尝试从 task_output.output 提取思考步骤")
                        thinking_steps = extract_thinking_steps_from_text(str(task_output.output))
            
            if thinking_steps:
                logger.info(f"从结果中提取到 {len(thinking_steps)} 个思考步骤")
            else:
                logger.warn("未能提取到任何思考步骤")
        
        # 提取结果文本
        result_text = None
        if hasattr(result, 'raw') and result.raw:
            result_text = result.raw
        elif hasattr(result, 'tasks_output') and result.tasks_output:
            if isinstance(result.tasks_output, list) and len(result.tasks_output) > 0:
                task_output = result.tasks_output[0]
                if hasattr(task_output, 'output') and task_output.output:
                    result_text = task_output.output
                elif hasattr(task_output, 'raw') and task_output.raw:
                    result_text = task_output.raw
                else:
                    result_text = str(task_output)
        elif hasattr(result, 'output') and result.output:
            result_text = result.output
        else:
            result_text = str(result)

        # 确保结果不为空
        if not result_text:
            result_text = "抱歉，我暂时无法处理您的请求。请稍后重试或联系管理员。"

        logger.info(f"Agent 执行完成，结果长度: {len(result_text)}, 工具调用次数: {len(tool_calls_list)}, 思考步骤数: {len(thinking_steps)}")
        return result_text, tool_calls_list, thinking_steps

    except Exception as e:
        logger.error(f"Agent 执行失败: {e}", exc_info=True)
        return f"执行过程中出现错误: {str(e)}", [], []


async def _execute_agent_sync(agent: Agent, user_input: str) -> str:
    """
    同步执行 Agent（用于流式输出中的后台执行）

    Args:
        agent: CrewAI Agent 实例
        user_input: 用户输入

    Returns:
        Agent 执行结果
    """
    try:
        # 创建 Task 对象
        task = Task(
            description=user_input,
            expected_output="一个清晰的、有帮助的回答",
            agent=agent
        )

        # 创建 Crew 并执行
        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )

        # 异步执行 Crew
        result = await crew.kickoff_async()

        # 提取结果文本
        result_text = None
        if hasattr(result, 'raw') and result.raw:
            result_text = result.raw
        elif hasattr(result, 'tasks_output') and result.tasks_output:
            if isinstance(result.tasks_output, list) and len(result.tasks_output) > 0:
                task_output = result.tasks_output[0]
                if hasattr(task_output, 'output') and task_output.output:
                    result_text = task_output.output
                elif hasattr(task_output, 'raw') and task_output.raw:
                    result_text = task_output.raw
                else:
                    result_text = str(task_output)
        elif hasattr(result, 'output') and result.output:
            result_text = result.output
        else:
            result_text = str(result)

        # 确保结果不为空
        if not result_text:
            result_text = "抱歉，我暂时无法处理您的请求。请稍后重试或联系管理员。"

        logger.info(f"Agent 执行完成，结果长度: {len(result_text)}")
        return result_text

    except Exception as e:
        logger.error(f"Agent 执行失败: {e}", exc_info=True)
        return f"执行过程中出现错误: {str(e)}"


def extract_thinking_steps_from_text(text: str) -> List[str]:
    """
    从文本中提取思考步骤

    Args:
        text: 输入文本

    Returns:
        思考步骤列表
    """
    if not text:
        return []

    thinking_steps = []

    # 查找思考相关的关键词
    thinking_patterns = [
        r'思考[：:]\s*(.+?)(?=\n|$)',
        r'分析[：:]\s*(.+?)(?=\n|$)',
        r'步骤\s*\d+[：:]\s*(.+?)(?=\n|$)',
        r'首先[，,]\s*(.+?)(?=[,，\n]|$)',
        r'然后[，,]\s*(.+?)(?=[,，\n]|$)',
        r'最后[，,]\s*(.+?)(?=[,，\n]|$)',
    ]

    for pattern in thinking_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            step = match.strip()
            if step and len(step) > 5:  # 过滤太短的步骤
                thinking_steps.append(step)

    # 如果没有找到明确的步骤，尝试按句子分割
    if not thinking_steps:
        sentences = re.split(r'[。！？\n]', text)
        for sentence in sentences[:3]:  # 只取前3个句子
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:
                thinking_steps.append(sentence)

    return thinking_steps[:5]  # 最多返回5个思考步骤
