package com.contract.ruleengine.entity;

import jakarta.persistence.*;
import lombok.Data;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.util.Map;

/**
 * 规则数据源实体
 */
@Entity
@Table(name = "rule_data_sources")
@Data
public class RuleDataSourceEntity {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @Column(name = "rule_id", nullable = false, length = 50)
    private String ruleId;
    
    @Column(name = "source_type", nullable = false, length = 50)
    private String sourceType;
    
    @Column(name = "field_name", length = 100)
    private String fieldName;
    
    @Column(name = "alias", nullable = false, length = 100)
    private String alias;
    
    @Column(name = "system_name", length = 100)
    private String systemName;
    
    @Column(name = "method_name", length = 100)
    private String methodName;
    
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "params", columnDefinition = "jsonb")
    private Map<String, Object> params;
    
    @Column(name = "extract_field", length = 100)
    private String extractField;
    
    @Column(name = "sort_order", nullable = false)
    private Integer sortOrder = 0;
}
