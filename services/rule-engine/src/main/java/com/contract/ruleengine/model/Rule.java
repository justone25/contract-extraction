package com.contract.ruleengine.model;

import lombok.Data;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * 规则模型（业务对象）
 */
@Data
public class Rule {
    private String ruleId;
    private String name;
    private String description;
    private int priority;
    private String severity;
    private boolean enabled;
    private String validationLogic;
    private String errorMessage;
    private String remedySuggestion;
    private List<DataSource> dataSources = new ArrayList<>();
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
    private String createdBy;
    private String updatedBy;
    private Integer version;
    
    @Data
    public static class DataSource {
        private String sourceType;
        private String fieldName;
        private String alias;
        private String systemName;
        private String methodName;
        private Map<String, Object> params;
        private String extractField;
        private int sortOrder;
    }
}
