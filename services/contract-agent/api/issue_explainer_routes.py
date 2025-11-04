"""
Issue Explainer Bot API 路由
"""
import logging
import uuid
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from issue_explainer import get_issue_explainer_agent
from utils.streaming_agent import process_agent_with_streaming, StreamEventType
from utils.sse_streaming import get_sse_optimizer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/issue-explainer", tags=["issue-explainer"])


class ExplainRequest(BaseModel):
    """差异解释请求"""
    business_id: Optional[str] = Field(None, description="业务编号（二选一）")
    batch_id: Optional[str] = Field(None, description="批次ID（二选一）")
    rule_ids: Optional[list[str]] = Field(None, description="规则ID列表（可选，只解释指定的规则）")
    focus_on_errors: bool = Field(True, description="是否重点关注错误规则（默认 true）")


class ExplainResponse(BaseModel):
    """差异解释响应"""
    conversation_id: str
    message_id: str
    sse_url: str


@router.post("/explain", response_model=ExplainResponse)
async def explain_differences(request: ExplainRequest):
    """
    解释规则校验结果中的差异
    
    根据业务编号或批次ID，获取规则校验结果，并生成自然语言解释和整改建议。
    """
    if not request.business_id and not request.batch_id:
        raise HTTPException(
            status_code=400,
            detail="Either business_id or batch_id is required"
        )
    
    # 生成会话 ID 和消息 ID
    conversation_id = str(uuid.uuid4())
    message_id = str(uuid.uuid4())
    
    # 构造 SSE URL
    sse_url = f"/api/issue-explainer/stream?conversation_id={conversation_id}&message_id={message_id}"
    
    logger.info(f"Issue explainer request: business_id={request.business_id}, "
                f"batch_id={request.batch_id}, rule_ids={request.rule_ids}")
    
    return ExplainResponse(
        conversation_id=conversation_id,
        message_id=message_id,
        sse_url=sse_url
    )


@router.get("/stream")
async def explain_stream(
    conversation_id: str,
    message_id: str,
    business_id: Optional[str] = None,
    batch_id: Optional[str] = None,
    rule_ids: Optional[str] = None,
    focus_on_errors: bool = True
):
    """
    SSE 流式响应 - 差异解释
    
    Args:
        conversation_id: 会话 ID
        message_id: 消息 ID
        business_id: 业务编号（可选）
        batch_id: 批次ID（可选）
        rule_ids: 规则ID列表，逗号分隔（可选）
        focus_on_errors: 是否重点关注错误规则（默认 true）
    """
    async def event_generator():
        """生成 SSE 事件"""
        try:
            # 获取 IssueExplainerBot Agent
            agent = await get_issue_explainer_agent()
            
            # 构造用户输入
            user_input_parts = ["请解释规则校验结果中的差异"]
            
            if business_id:
                user_input_parts.append(f"业务编号：{business_id}")
            
            if batch_id:
                user_input_parts.append(f"批次ID：{batch_id}")
            
            if rule_ids:
                rule_list = [r.strip() for r in rule_ids.split(",")]
                user_input_parts.append(f"重点关注规则：{', '.join(rule_list)}")
            
            if focus_on_errors:
                user_input_parts.append("请重点关注错误规则，详细说明差异原因和整改建议")
            
            user_input = "\n".join(user_input_parts)
            
            # 获取 SSE 流式优化器
            sse_optimizer = get_sse_optimizer()
            
            # 处理 Agent 任务
            async for event in process_agent_with_streaming(
                agent=agent,
                user_input=user_input,
                conversation_id=conversation_id,
                message_id=message_id
            ):
                # 优化并发送事件
                optimized_event = sse_optimizer.optimize_event(event)
                if optimized_event:
                    yield optimized_event
                    
        except Exception as e:
            logger.error(f"Error in issue explainer stream: {e}", exc_info=True)
            yield f"data: {StreamEventType.ERROR.value}: {str(e)}\n\n"
    
    return EventSourceResponse(event_generator())


@router.post("/explain-sync")
async def explain_differences_sync(request: ExplainRequest):
    """
    同步解释差异（非流式）
    
    直接返回解释结果，不需要 SSE 流式响应。
    """
    if not request.business_id and not request.batch_id:
        raise HTTPException(
            status_code=400,
            detail="Either business_id or batch_id is required"
        )
    
    try:
        # 获取 IssueExplainerBot Agent
        agent = await get_issue_explainer_agent()
        
        # 构造用户输入
        user_input_parts = ["请解释规则校验结果中的差异"]
        
        if request.business_id:
            user_input_parts.append(f"业务编号：{request.business_id}")
        
        if request.batch_id:
            user_input_parts.append(f"批次ID：{request.batch_id}")
        
        if request.rule_ids:
            user_input_parts.append(f"重点关注规则：{', '.join(request.rule_ids)}")
        
        if request.focus_on_errors:
            user_input_parts.append("请重点关注错误规则")
        
        user_input = "\n".join(user_input_parts)
        
        # 创建任务
        from crewai import Task
        task = Task(
            description=user_input,
            agent=agent
        )
        
        # 执行任务
        from crewai import Crew
        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )
        
        result = crew.kickoff()
        
        return {
            "success": True,
            "explanation": str(result),
            "business_id": request.business_id,
            "batch_id": request.batch_id
        }
        
    except Exception as e:
        logger.error(f"Error in synchronous issue explainer: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to explain differences: {str(e)}"
        )

