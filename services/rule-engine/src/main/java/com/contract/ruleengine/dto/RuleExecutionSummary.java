package com.contract.ruleengine.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 规则执行汇总结果
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class RuleExecutionSummary {
    
    /**
     * 批次ID
     */
    private String batchId;
    
    /**
     * 业务ID
     */
    private String businessId;
    
    /**
     * 文档类型
     */
    private String documentType;
    
    /**
     * 总规则数
     */
    private Integer totalRules;
    
    /**
     * 通过的规则数
     */
    private Integer passedRules;
    
    /**
     * 警告的规则数
     */
    private Integer warningRules;
    
    /**
     * 错误的规则数
     */
    private Integer errorRules;
    
    /**
     * 执行状态
     */
    private String executionStatus;
    
    /**
     * 开始时间
     */
    private LocalDateTime startTime;
    
    /**
     * 结束时间
     */
    private LocalDateTime endTime;
    
    /**
     * 执行时长（毫秒）
     */
    private Long durationMs;
    
    /**
     * 执行人
     */
    private String executedBy;
    
    /**
     * 规则执行结果列表
     */
    private List<RuleTestResult> results;
    
    /**
     * 是否全部通过
     */
    public boolean isAllPassed() {
        return errorRules == 0 && warningRules == 0;
    }
    
    /**
     * 是否有错误
     */
    public boolean hasErrors() {
        return errorRules > 0;
    }
    
    /**
     * 是否有警告
     */
    public boolean hasWarnings() {
        return warningRules > 0;
    }
}
