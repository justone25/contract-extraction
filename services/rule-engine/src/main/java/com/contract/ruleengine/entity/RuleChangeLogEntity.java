package com.contract.ruleengine.entity;

import jakarta.persistence.*;
import lombok.Data;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.LocalDateTime;

/**
 * 规则变更日志实体
 */
@Entity
@Table(name = "rule_change_log")
@Data
public class RuleChangeLogEntity {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @Column(name = "rule_id", nullable = false, length = 50)
    private String ruleId;
    
    @Column(name = "action", nullable = false, length = 20)
    private String action;
    
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "old_value", columnDefinition = "jsonb")
    private Object oldValue;
    
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "new_value", columnDefinition = "jsonb")
    private Object newValue;
    
    @Column(name = "changed_by", length = 100)
    private String changedBy;
    
    @CreationTimestamp
    @Column(name = "changed_at", updatable = false)
    private LocalDateTime changedAt;
    
    @Column(name = "change_reason", columnDefinition = "TEXT")
    private String changeReason;
}
