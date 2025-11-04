"""
API Gateway Service - 路由定义
"""
import logging
import time
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime
import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from config import settings, get_service_urls
from models import (
    ContractCheckRequest,
    ContractCheckResult,
    RuleResult
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["contract-check"])


async def forward_request(
    service_name: str,
    method: str,
    path: str,
    params: Optional[Dict] = None,
    json_data: Optional[Dict] = None,
    files: Optional[Dict] = None,
    timeout: Optional[float] = None
) -> Dict[str, Any]:
    """
    转发请求到后端服务
    
    Args:
        service_name: 服务名称
        method: HTTP 方法
        path: 请求路径
        params: URL 参数
        json_data: JSON 数据
        files: 文件数据
        timeout: 超时时间（秒）
    
    Returns:
        响应数据
    """
    service_urls = get_service_urls()
    base_url = service_urls.get(service_name)
    
    if not base_url:
        raise HTTPException(
            status_code=500,
            detail=f"Service {service_name} not configured"
        )
    
    url = f"{base_url}{path}"
    timeout = timeout or settings.REQUEST_TIMEOUT
    
    logger.info(f"Forwarding {method} request to {service_name}: {url}")
    
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if method.upper() == "GET":
                response = await client.get(url, params=params)
            elif method.upper() == "POST":
                if files:
                    response = await client.post(url, data=params, files=files)
                else:
                    response = await client.post(url, params=params, json=json_data)
            elif method.upper() == "PUT":
                response = await client.put(url, params=params, json=json_data)
            elif method.upper() == "DELETE":
                response = await client.delete(url, params=params)
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
    except httpx.TimeoutException:
        logger.error(f"Request to {service_name} timed out after {timeout}s")
        raise HTTPException(
            status_code=504,
            detail=f"Request to {service_name} timed out"
        )
    except httpx.HTTPStatusError as e:
        logger.error(f"Request to {service_name} failed: {e.response.status_code} - {e.response.text}")
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Request to {service_name} failed: {e.response.text}"
        )
    except Exception as e:
        logger.error(f"Error forwarding request to {service_name}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error forwarding request to {service_name}: {str(e)}"
        )


@router.post("/contract-check", response_model=ContractCheckResult)
async def contract_check(request: ContractCheckRequest):
    """
    批量合同校验接口（供放款系统调用）
    
    这是核心接口，用于：
    1. 接收业务编号和文档ID列表
    2. 自动提取字段（如果启用）
    3. 执行规则校验
    4. 返回结构化结果用于阻断或提示
    """
    start_time = time.time()
    batch_id = str(uuid.uuid4())
    
    logger.info(f"Contract check request: business_id={request.business_id}, "
                f"document_ids={request.document_ids}, rule_set={request.rule_set}")
    
    try:
        # 1. 获取文档信息（如果提供了 document_ids，则查询这些文档；否则查询该业务的所有文档）
        document_ids = request.document_ids
        if not document_ids:
            # 查询该业务的所有文档
            logger.info(f"Querying all documents for business_id: {request.business_id}")
            documents_response = await forward_request(
                "document-ingestor",
                "GET",
                f"/api/v1/documents/business/{request.business_id}"
            )
            
            if documents_response and "documents" in documents_response:
                document_ids = [doc["id"] for doc in documents_response["documents"]]
                logger.info(f"Found {len(document_ids)} documents for business_id: {request.business_id}")
            else:
                logger.warning(f"No documents found for business_id: {request.business_id}")
                document_ids = []
        
        if not document_ids:
            raise HTTPException(
                status_code=404,
                detail=f"No documents found for business_id: {request.business_id}"
            )
        
        # 2. 提取字段（如果启用）
        extracted_fields = {}
        if request.auto_extract_fields:
            logger.info(f"Auto-extracting fields for {len(document_ids)} documents...")
            
            # 对每个文档提取字段
            for document_id in document_ids:
                try:
                    # 获取文档信息
                    doc_response = await forward_request(
                        "document-ingestor",
                        "GET",
                        f"/api/v1/document/{document_id}"
                    )
                    
                    if not doc_response:
                        logger.warning(f"Document {document_id} not found, skipping")
                        continue
                    
                    document_type = doc_response.get("contract_type")
                    if not document_type or document_type == "unknown":
                        logger.warning(f"Document {document_id} has unknown type, skipping")
                        continue
                    
                    # 获取文档文本内容（OCR 结果）
                    ocr_text = doc_response.get("ocr_text") or doc_response.get("text_content") or ""
                    if not ocr_text:
                        logger.warning(f"Document {document_id} has no OCR text, skipping")
                        continue
                    
                    # 调用字段提取服务
                    # 首先获取字段列表（根据规则集合和文档类型）
                    rule_set_str = ",".join(request.rule_set) if request.rule_set else "all"
                    
                    # 1. 获取需要提取的字段列表
                    get_fields_request = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "get_fields_by_rules",
                            "arguments": {
                                "document_type": document_type,
                                "rule_set": rule_set_str,
                                "only_current_scenario": True
                            }
                        }
                    }
                    
                    fields_response = await forward_request(
                        "field-extractor",
                        "POST",
                        "/mcp",
                        json_data=get_fields_request,
                        timeout=30
                    )
                    
                    if not fields_response or "result" not in fields_response:
                        logger.warning(f"Failed to get fields for document {document_id}, skipping")
                        continue
                    
                    fields_data = fields_response["result"]
                    field_details = fields_data.get("field_details", [])
                    
                    if not field_details:
                        logger.warning(f"No fields to extract for document {document_id}, skipping")
                        continue
                    
                    # 2. 转换字段格式（从 field_details 提取 field_name, field_description, field_type）
                    fields_for_extraction = [
                        {
                            "field_name": f["field_name"],
                            "field_description": f["field_description"],
                            "field_type": f["field_type"]
                        }
                        for f in field_details
                    ]
                    
                    # 3. 调用字段提取
                    field_extract_request = {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "field_extract",
                            "arguments": {
                                "document_id": document_id,
                                "contract_text": ocr_text,
                                "fields": fields_for_extraction,
                                "save_to_db": True
                            }
                        }
                    }
                    
                    extract_response = await forward_request(
                        "field-extractor",
                        "POST",
                        "/mcp",
                        json_data=field_extract_request,
                        timeout=60
                    )
                    
                    if extract_response and "result" in extract_response:
                        doc_extracted_fields = extract_response["result"].get("extracted_fields", {})
                        # 合并到总的 extracted_fields（使用 document_id 作为前缀避免冲突）
                        for field_name, field_value in doc_extracted_fields.items():
                            key = f"{document_id}.{field_name}" if len(document_ids) > 1 else field_name
                            extracted_fields[key] = field_value
                        logger.info(f"Extracted {len(doc_extracted_fields)} fields from document {document_id}")
                    else:
                        logger.warning(f"Failed to extract fields from document {document_id}")
                    
                except Exception as e:
                    logger.error(f"Error extracting fields for document {document_id}: {e}", exc_info=True)
                    continue
        
        # 3. 执行规则校验
        logger.info(f"Executing rules for business_id: {request.business_id}...")
        
        rule_set_str = ",".join(request.rule_set) if request.rule_set else None
        
        # 调用 rule-engine 的 MCP 接口执行规则
        rule_execution_request = {
            "business_id": request.business_id,
            "document_type": None,  # 可以从文档信息中获取
            "extracted_fields": extracted_fields,
            "external_data": None,
            "rule_set": rule_set_str
        }
        
        # 通过 MCP 接口调用 rule-engine
        # 注意：rule-engine 的 MCP 路径是 /mcp（根据 MCPController 的 @RequestMapping("/mcp")）
        rule_result = await forward_request(
            "rule-engine",
            "POST",
            "/mcp",
            json_data={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "run_rules",
                    "arguments": rule_execution_request
                }
            }
        )
        
        # 解析规则执行结果
        if rule_result and "result" in rule_result:
            execution_summary = rule_result["result"]
        else:
            raise HTTPException(
                status_code=500,
                detail="Invalid response from rule-engine"
            )
        
        # 4. 构造返回结果
        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000
        
        # 转换规则结果
        rule_results = []
        if "results" in execution_summary:
            for r in execution_summary["results"]:
                rule_results.append(RuleResult(
                    rule_id=r.get("rule_id", ""),
                    rule_name=r.get("rule_name", ""),
                    passed=r.get("passed", False),
                    status="pass" if r.get("passed") else ("warn" if r.get("severity") == "warn" else "error"),
                    message=r.get("message"),
                    error_message=r.get("error_message"),
                    remedy_suggestion=r.get("remedy_suggestion"),
                    evidence=r.get("details", {}),
                    execution_time=r.get("execution_time")
                ))
        
        result = ContractCheckResult(
            business_id=request.business_id,
            batch_id=batch_id,
            status="completed",
            total_rules=execution_summary.get("total_rules", 0),
            passed_rules=execution_summary.get("passed_rules", 0),
            warning_rules=execution_summary.get("warning_rules", 0),
            error_rules=execution_summary.get("error_rules", 0),
            start_time=datetime.fromtimestamp(start_time),
            end_time=datetime.fromtimestamp(end_time),
            duration_ms=duration_ms,
            results=rule_results,
            extracted_fields=extracted_fields if extracted_fields else None,
            confirmation_status="pending_manual_review"
        )
        
        # 5. 保存结果到数据库（如果启用）
        if request.save_to_db:
            try:
                logger.info(f"Saving results to database for batch_id: {batch_id}")
                # 调用 report-writer 的 MCP 接口保存结果
                await forward_request(
                    "report-writer",
                    "POST",
                    "/mcp",
                    json_data={
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "save_report_to_db",
                            "arguments": {
                                "business_id": request.business_id,
                                "batch_id": batch_id,
                                "confirmation_status": "pending_manual_review"
                            }
                        }
                    }
                )
            except Exception as e:
                logger.error(f"Error saving results to database: {e}", exc_info=True)
                # 不抛出异常，因为结果已经生成
        
        logger.info(f"Contract check completed: business_id={request.business_id}, "
                   f"batch_id={batch_id}, duration={duration_ms:.2f}ms")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in contract check: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


# 文档相关路由（转发到 document-ingestor）
@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """获取文档信息"""
    return await forward_request(
        "document-ingestor",
        "GET",
        f"/api/v1/document/{document_id}"
    )


@router.get("/documents/business/{business_id}")
async def get_documents_by_business(business_id: str):
    """获取业务的所有文档"""
    return await forward_request(
        "document-ingestor",
        "GET",
        f"/api/v1/documents/business/{business_id}"
    )


# 报告相关路由（转发到 report-writer）
@router.get("/reports/{business_id}")
async def get_report(business_id: str):
    """获取报告信息"""
    return await forward_request(
        "report-writer",
        "GET",
        f"/api/v1/reports/{business_id}"
    )

