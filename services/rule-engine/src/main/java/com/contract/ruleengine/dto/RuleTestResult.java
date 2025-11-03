package com.contract.ruleengine.dto;

import lombok.Data;
import lombok.Builder;
import java.time.LocalDateTime;
import java.util.Map;
import java.util.List;

/**
 * 规则测试结果
 */
@Data
@Builder
@lombok.NoArgsConstructor
@lombok.AllArgsConstructor
public class RuleTestResult {
    
    /**
     * 规则ID
     */
    private String ruleId;
    
    /**
     * 规则名称
     */
    private String ruleName;
    
    /**
     * 测试是否通过
     */
    private boolean passed;
    
    /**
     * 执行结果消息
     */
    private String message;
    
    /**
     * 错误消息（如果有）
     */
    private String errorMessage;
    
    /**
     * 整改建议（如果规则未通过）
     */
    private String remedySuggestion;
    
    /**
     * 执行时间
     */
    private LocalDateTime executionTime;
    
    /**
     * 执行耗时（毫秒）
     */
    private long executionDuration;
    
    /**
     * 规则执行的详细信息
     */
    private RuleExecutionDetails details;
    
    /**
     * 规则执行详细信息
     */
    @Data
    @Builder
    @lombok.NoArgsConstructor
    @lombok.AllArgsConstructor
    public static class RuleExecutionDetails {
        
        /**
         * 输入数据
         */
        private Map<String, Object> inputData;
        
        /**
         * 数据源获取的数据
         */
        private Map<String, Object> dataSourceValues;
        
        /**
         * 验证逻辑表达式
         */
        private String validationLogic;
        
        /**
         * 表达式计算结果
         */
        private Object expressionResult;
        
        /**
         * 执行步骤
         */
        private List<String> executionSteps;
        
        /**
         * 错误详情（如果有）
         */
        private String errorDetails;
    }
}
