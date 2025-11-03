package com.contract.ruleengine.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;
import java.util.Map;

/**
 * 规则测试请求
 */
@Data
public class RuleTestRequest {
    
    /**
     * 业务ID
     */
    @JsonProperty(value = "business_id", access = JsonProperty.Access.WRITE_ONLY)
    private String businessId;
    
    /**
     * 提取的字段数据
     * key: 字段名
     * value: 字段值
     */
    @JsonProperty("extracted_fields")
    private Map<String, Object> extractedFields;
    
    /**
     * 外部系统数据（可选，用于模拟外部数据源）
     */
    @JsonProperty("external_data")
    private Map<String, Object> externalData;
    
    /**
     * 测试模式（可选）
     * - mock: 使用模拟数据
     * - real: 调用真实外部系统
     */
    @JsonProperty("test_mode")
    private String testMode = "mock";
    
    /**
     * 文档类型（可选）
     */
    @JsonProperty("document_type")
    private String documentType;
    
    /**
     * 执行人（可选）
     */
    @JsonProperty("executed_by")
    private String executedBy;
}
