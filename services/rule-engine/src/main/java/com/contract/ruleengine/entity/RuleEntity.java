package com.contract.ruleengine.entity;

import jakarta.persistence.*;
import lombok.Data;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * 规则实体
 */
@Entity
@Table(name = "rules")
@Data
public class RuleEntity {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @Column(name = "rule_id", unique = true, nullable = false, length = 50)
    private String ruleId;
    
    @Column(name = "rule_code", length = 20)
    private String ruleCode;
    
    @Column(name = "rule_name", nullable = false, length = 200)
    private String ruleName;
    
    @Column(name = "category", length = 50)
    private String category;
    
    @Column(name = "description", columnDefinition = "TEXT")
    private String description;
    
    @Column(name = "priority", nullable = false)
    private Integer priority = 100;
    
    @Column(name = "severity", nullable = false, length = 20)
    private String severity = "error";
    
    @Column(name = "enabled", nullable = false)
    private Boolean enabled = true;
    
    @Column(name = "validation_logic", nullable = false, columnDefinition = "TEXT")
    private String validationLogic;
    
    @Column(name = "error_message", columnDefinition = "TEXT")
    private String errorMessage;
    
    @Column(name = "remedy_suggestion", columnDefinition = "TEXT")
    private String remedySuggestion;
    
    @CreationTimestamp
    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;
    
    @UpdateTimestamp
    @Column(name = "updated_at")
    private LocalDateTime updatedAt;
    
    @Column(name = "created_by", length = 100)
    private String createdBy;
    
    @Column(name = "updated_by", length = 100)
    private String updatedBy;
    
    @Version
    @Column(name = "version")
    private Integer version = 1;
    
    @OneToMany(cascade = CascadeType.ALL, orphanRemoval = true, fetch = FetchType.LAZY)
    @JoinColumn(name = "rule_id", referencedColumnName = "rule_id")
    @OrderBy("sortOrder ASC")
    private List<RuleDataSourceEntity> dataSources = new ArrayList<>();
    
    /**
     * 手动加载数据源（避免重复）
     */
    @Transient
    public List<RuleDataSourceEntity> getUniqueDataSources() {
        if (dataSources == null) {
            return new ArrayList<>();
        }
        // 使用 LinkedHashSet 去重并保持顺序
        return new ArrayList<>(new java.util.LinkedHashSet<>(dataSources));
    }
}
