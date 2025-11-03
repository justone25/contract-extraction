package com.contract.ruleengine.executor;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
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
     * 执行状态: PASS, FAIL, WARNING, ERROR, SKIPPED
     */
    private ExecutionStatus status;
    
    /**
     * 是否通过
     */
    private Boolean passed;
    
    /**
     * 错误消息
     */
    private String message;
    
    /**
     * 证据数据
     */
    private Map<String, Object> evidence;
    
    /**
     * 补救建议
     */
    private String remedySuggestion;
    
    /**
     * 执行时间
     */
    private LocalDateTime executionTime;
    
    /**
     * 执行耗时（毫秒）
     */
    private Long executionDuration;
    
    /**
     * 额外元数据
     */
    private Map<String, Object> metadata;
    
    /**
     * 执行状态枚举
     */
    public enum ExecutionStatus {
        PASS,       // 通过
        FAIL,       // 失败
        WARNING,    // 警告
        ERROR,      // 错误
        SKIPPED     // 跳过
    }
}
