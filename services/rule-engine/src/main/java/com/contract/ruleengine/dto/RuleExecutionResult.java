package com.contract.ruleengine.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;

/**
 * 规则执行结果
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class RuleExecutionResult {
    
    /**
     * 规则 ID
     */
    private String ruleId;
    
    /**
     * 规则名称
     */
    private String ruleName;
    
    /**
     * 是否通过
     */
    private boolean passed;
    
    /**
     * 执行状态: success, failed, error
     */
    private String status;
    
    /**
     * 结果消息
     */
    private String message;
    
    /**
     * 错误详情（如果有）
     */
    private String errorDetail;
    
    /**
     * 证据数据
     */
    @Builder.Default
    private Map<String, Object> evidence = new HashMap<>();
    
    /**
     * 执行时间（毫秒）
     */
    private Long executionTimeMs;
    
    /**
     * 执行时间戳
     */
    private LocalDateTime executedAt;
    
    /**
     * 整改建议
     */
    private String remedySuggestion;
    
    /**
     * 创建成功结果
     */
    public static RuleExecutionResult success(String ruleId, String ruleName, Map<String, Object> evidence) {
        return RuleExecutionResult.builder()
                .ruleId(ruleId)
                .ruleName(ruleName)
                .passed(true)
                .status("success")
                .message("规则校验通过")
                .evidence(evidence)
                .executedAt(LocalDateTime.now())
                .build();
    }
    
    /**
     * 创建失败结果
     */
    public static RuleExecutionResult failed(String ruleId, String ruleName, String message, 
                                            String remedySuggestion, Map<String, Object> evidence) {
        return RuleExecutionResult.builder()
                .ruleId(ruleId)
                .ruleName(ruleName)
                .passed(false)
                .status("failed")
                .message(message)
                .remedySuggestion(remedySuggestion)
                .evidence(evidence)
                .executedAt(LocalDateTime.now())
                .build();
    }
    
    /**
     * 创建错误结果
     */
    public static RuleExecutionResult error(String ruleId, String ruleName, String errorMessage, String errorDetail) {
        return RuleExecutionResult.builder()
                .ruleId(ruleId)
                .ruleName(ruleName)
                .passed(false)
                .status("error")
                .message("规则执行出错: " + errorMessage)
                .errorDetail(errorDetail)
                .executedAt(LocalDateTime.now())
                .build();
    }
}
