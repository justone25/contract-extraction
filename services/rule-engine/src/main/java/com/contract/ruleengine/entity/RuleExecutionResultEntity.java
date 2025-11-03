package com.contract.ruleengine.entity;

import jakarta.persistence.*;
import lombok.Data;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.LocalDateTime;
import java.util.Map;

/**
 * 规则执行结果实体
 */
@Data
@lombok.Builder
@lombok.NoArgsConstructor
@lombok.AllArgsConstructor
@Entity
@Table(name = "rule_execution_result")
public class RuleExecutionResultEntity {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @Column(name = "batch_id", nullable = false, length = 50)
    private String batchId;
    
    @Column(name = "rule_id", nullable = false, length = 50)
    private String ruleId;
    
    @Column(name = "rule_code", length = 20)
    private String ruleCode;
    
    @Column(name = "rule_name", length = 200)
    private String ruleName;
    
    @Column(name = "business_id", nullable = false, length = 100)
    private String businessId;
    
    @Column(name = "passed", nullable = false)
    private Boolean passed;
    
    @Column(name = "severity", length = 20)
    private String severity;
    
    @Column(name = "error_message", columnDefinition = "TEXT")
    private String errorMessage;
    
    @Column(name = "remedy_suggestion", columnDefinition = "TEXT")
    private String remedySuggestion;
    
    @Column(name = "execution_time", nullable = false)
    private LocalDateTime executionTime;
    
    @Column(name = "execution_duration_ms")
    private Long executionDurationMs;
    
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "input_data", columnDefinition = "jsonb")
    private Map<String, Object> inputData;
    
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "data_source_values", columnDefinition = "jsonb")
    private Map<String, Object> dataSourceValues;
    
    @Column(name = "validation_logic", columnDefinition = "TEXT")
    private String validationLogic;
    
    @Column(name = "expression_result")
    private Boolean expressionResult;
    
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "execution_steps", columnDefinition = "jsonb")
    private java.util.List<String> executionSteps;
    
    @Column(name = "created_at")
    private LocalDateTime createdAt;
    
    @PrePersist
    protected void onCreate() {
        if (createdAt == null) {
            createdAt = LocalDateTime.now();
        }
        if (executionTime == null) {
            executionTime = LocalDateTime.now();
        }
    }
}
