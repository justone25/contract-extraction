package com.contract.ruleengine.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * 规则 DTO
 */
@Data
public class RuleDTO {
    
    @JsonProperty("rule_id")
    @NotBlank(message = "规则ID不能为空")
    private String ruleId;
    
    @JsonProperty("rule_name")
    @NotBlank(message = "规则名称不能为空")
    private String ruleName;
    
    private String description;
    
    @NotNull(message = "优先级不能为空")
    private Integer priority;
    
    @NotBlank(message = "严重级别不能为空")
    private String severity;
    
    private Boolean enabled = true;
    
    @JsonProperty("validation_logic")
    @NotBlank(message = "规则逻辑不能为空")
    private String validationLogic;
    
    @JsonProperty("error_message")
    private String errorMessage;
    
    @JsonProperty("remedy_suggestion")
    private String remedySuggestion;
    
    @JsonProperty("data_sources")
    private List<DataSourceDTO> dataSources = new ArrayList<>();
    
    @JsonProperty("created_at")
    private LocalDateTime createdAt;
    
    @JsonProperty("updated_at")
    private LocalDateTime updatedAt;
    
    @JsonProperty("created_by")
    private String createdBy;
    
    @JsonProperty("updated_by")
    private String updatedBy;
    
    private Integer version;
    
    @Data
    public static class DataSourceDTO {
        @JsonProperty("source_type")
        @NotBlank(message = "数据源类型不能为空")
        private String sourceType;
        
        @JsonProperty("field_name")
        private String fieldName;
        
        @NotBlank(message = "别名不能为空")
        private String alias;
        
        @JsonProperty("system_name")
        private String systemName;
        
        @JsonProperty("method_name")
        private String methodName;
        
        private Object params;
        
        @JsonProperty("extract_field")
        private String extractField;
        
        @JsonProperty("sort_order")
        private Integer sortOrder = 0;
    }
}
