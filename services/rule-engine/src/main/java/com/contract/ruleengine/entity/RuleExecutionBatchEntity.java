package com.contract.ruleengine.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/**
 * 规则执行批次实体
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@Entity
@Table(name = "rule_execution_batch")
public class RuleExecutionBatchEntity {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @Column(name = "batch_id", unique = true, nullable = false, length = 50)
    private String batchId;
    
    @Column(name = "business_id", nullable = false, length = 100)
    private String businessId;
    
    @Column(name = "document_type", length = 50)
    private String documentType;
    
    @Column(name = "total_rules", nullable = false)
    private Integer totalRules = 0;
    
    @Column(name = "passed_rules", nullable = false)
    private Integer passedRules = 0;
    
    @Column(name = "warning_rules", nullable = false)
    private Integer warningRules = 0;
    
    @Column(name = "error_rules", nullable = false)
    private Integer errorRules = 0;
    
    @Column(name = "execution_status", nullable = false, length = 20)
    private String executionStatus = "running";
    
    @Column(name = "start_time", nullable = false)
    private LocalDateTime startTime;
    
    @Column(name = "end_time")
    private LocalDateTime endTime;
    
    @Column(name = "duration_ms")
    private Long durationMs;
    
    @Column(name = "executed_by", length = 100)
    private String executedBy;
    
    @Column(name = "created_at")
    private LocalDateTime createdAt;
    
    @PrePersist
    protected void onCreate() {
        if (createdAt == null) {
            createdAt = LocalDateTime.now();
        }
        if (startTime == null) {
            startTime = LocalDateTime.now();
        }
    }
}
