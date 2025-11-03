package com.contract.ruleengine.mapper;

import com.contract.ruleengine.dto.RuleDTO;
import com.contract.ruleengine.entity.RuleDataSourceEntity;
import com.contract.ruleengine.entity.RuleEntity;
import com.contract.ruleengine.model.Rule;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 规则映射器
 * 负责实体、模型和DTO之间的转换
 */
@Component
public class RuleMapper {
    
    /**
     * Entity -> Model
     */
    public Rule toModel(RuleEntity entity) {
        if (entity == null) {
            return null;
        }
        
        Rule rule = new Rule();
        rule.setRuleId(entity.getRuleId());
        rule.setName(entity.getRuleName());
        rule.setDescription(entity.getDescription());
        rule.setPriority(entity.getPriority());
        rule.setSeverity(entity.getSeverity());
        rule.setEnabled(entity.getEnabled());
        rule.setValidationLogic(entity.getValidationLogic());
        rule.setErrorMessage(entity.getErrorMessage());
        rule.setRemedySuggestion(entity.getRemedySuggestion());
        rule.setCreatedAt(entity.getCreatedAt());
        rule.setUpdatedAt(entity.getUpdatedAt());
        rule.setCreatedBy(entity.getCreatedBy());
        rule.setUpdatedBy(entity.getUpdatedBy());
        rule.setVersion(entity.getVersion());
        
        // 转换数据源
        if (entity.getDataSources() != null) {
            List<Rule.DataSource> dataSources = entity.getDataSources().stream()
                    .map(this::toDataSourceModel)
                    .collect(Collectors.toList());
            rule.setDataSources(dataSources);
        }
        
        return rule;
    }
    
    /**
     * Model -> Entity
     */
    public RuleEntity toEntity(Rule rule) {
        if (rule == null) {
            return null;
        }
        
        RuleEntity entity = new RuleEntity();
        entity.setRuleId(rule.getRuleId());
        entity.setRuleName(rule.getName());
        entity.setDescription(rule.getDescription());
        entity.setPriority(rule.getPriority());
        entity.setSeverity(rule.getSeverity());
        entity.setEnabled(rule.isEnabled());
        entity.setValidationLogic(rule.getValidationLogic());
        entity.setErrorMessage(rule.getErrorMessage());
        entity.setRemedySuggestion(rule.getRemedySuggestion());
        entity.setCreatedBy(rule.getCreatedBy());
        entity.setUpdatedBy(rule.getUpdatedBy());
        
        // 转换数据源
        if (rule.getDataSources() != null) {
            List<RuleDataSourceEntity> dataSources = rule.getDataSources().stream()
                    .map(ds -> toDataSourceEntity(ds, rule.getRuleId()))
                    .collect(Collectors.toList());
            entity.setDataSources(dataSources);
        }
        
        return entity;
    }
    
    /**
     * Model -> DTO
     */
    public RuleDTO toDTO(Rule rule) {
        if (rule == null) {
            return null;
        }
        
        RuleDTO dto = new RuleDTO();
        dto.setRuleId(rule.getRuleId());
        dto.setRuleName(rule.getName());
        dto.setDescription(rule.getDescription());
        dto.setPriority(rule.getPriority());
        dto.setSeverity(rule.getSeverity());
        dto.setEnabled(rule.isEnabled());
        dto.setValidationLogic(rule.getValidationLogic());
        dto.setErrorMessage(rule.getErrorMessage());
        dto.setRemedySuggestion(rule.getRemedySuggestion());
        dto.setCreatedAt(rule.getCreatedAt());
        dto.setUpdatedAt(rule.getUpdatedAt());
        dto.setCreatedBy(rule.getCreatedBy());
        dto.setUpdatedBy(rule.getUpdatedBy());
        dto.setVersion(rule.getVersion());
        
        // 转换数据源
        if (rule.getDataSources() != null) {
            List<RuleDTO.DataSourceDTO> dataSources = rule.getDataSources().stream()
                    .map(this::toDataSourceDTO)
                    .collect(Collectors.toList());
            dto.setDataSources(dataSources);
        }
        
        return dto;
    }
    
    /**
     * DTO -> Model
     */
    public Rule toModel(RuleDTO dto) {
        if (dto == null) {
            return null;
        }
        
        Rule rule = new Rule();
        rule.setRuleId(dto.getRuleId());
        rule.setName(dto.getRuleName());
        rule.setDescription(dto.getDescription());
        rule.setPriority(dto.getPriority());
        rule.setSeverity(dto.getSeverity());
        rule.setEnabled(dto.getEnabled());
        rule.setValidationLogic(dto.getValidationLogic());
        rule.setErrorMessage(dto.getErrorMessage());
        rule.setRemedySuggestion(dto.getRemedySuggestion());
        
        // 转换数据源
        if (dto.getDataSources() != null) {
            List<Rule.DataSource> dataSources = dto.getDataSources().stream()
                    .map(this::toDataSourceModel)
                    .collect(Collectors.toList());
            rule.setDataSources(dataSources);
        }
        
        return rule;
    }
    
    /**
     * DataSourceEntity -> DataSourceModel
     */
    private Rule.DataSource toDataSourceModel(RuleDataSourceEntity entity) {
        Rule.DataSource ds = new Rule.DataSource();
        ds.setSourceType(entity.getSourceType());
        ds.setFieldName(entity.getFieldName());
        ds.setAlias(entity.getAlias());
        ds.setSystemName(entity.getSystemName());
        ds.setMethodName(entity.getMethodName());
        ds.setParams(entity.getParams());
        ds.setExtractField(entity.getExtractField());
        ds.setSortOrder(entity.getSortOrder());
        return ds;
    }
    
    /**
     * DataSourceModel -> DataSourceEntity
     */
    private RuleDataSourceEntity toDataSourceEntity(Rule.DataSource ds, String ruleId) {
        RuleDataSourceEntity entity = new RuleDataSourceEntity();
        entity.setRuleId(ruleId);
        entity.setSourceType(ds.getSourceType());
        entity.setFieldName(ds.getFieldName());
        entity.setAlias(ds.getAlias());
        entity.setSystemName(ds.getSystemName());
        entity.setMethodName(ds.getMethodName());
        entity.setParams(ds.getParams());
        entity.setExtractField(ds.getExtractField());
        entity.setSortOrder(ds.getSortOrder());
        return entity;
    }
    
    /**
     * DataSourceModel -> DataSourceDTO
     */
    private RuleDTO.DataSourceDTO toDataSourceDTO(Rule.DataSource ds) {
        RuleDTO.DataSourceDTO dto = new RuleDTO.DataSourceDTO();
        dto.setSourceType(ds.getSourceType());
        dto.setFieldName(ds.getFieldName());
        dto.setAlias(ds.getAlias());
        dto.setSystemName(ds.getSystemName());
        dto.setMethodName(ds.getMethodName());
        dto.setParams(ds.getParams());
        dto.setExtractField(ds.getExtractField());
        dto.setSortOrder(ds.getSortOrder());
        return dto;
    }
    
    /**
     * DataSourceDTO -> DataSourceModel
     */
    private Rule.DataSource toDataSourceModel(RuleDTO.DataSourceDTO dto) {
        Rule.DataSource ds = new Rule.DataSource();
        ds.setSourceType(dto.getSourceType());
        ds.setFieldName(dto.getFieldName());
        ds.setAlias(dto.getAlias());
        ds.setSystemName(dto.getSystemName());
        ds.setMethodName(dto.getMethodName());
        
        // 处理 params（可能是 Map 或其他类型）
        if (dto.getParams() instanceof Map) {
            @SuppressWarnings("unchecked")
            Map<String, Object> params = (Map<String, Object>) dto.getParams();
            ds.setParams(params);
        } else if (dto.getParams() != null) {
            // 如果不是 Map，尝试转换
            Map<String, Object> params = new HashMap<>();
            params.put("value", dto.getParams());
            ds.setParams(params);
        }
        
        ds.setExtractField(dto.getExtractField());
        ds.setSortOrder(dto.getSortOrder() != null ? dto.getSortOrder() : 0);
        return ds;
    }
    
    /**
     * 批量转换 Entity -> Model
     */
    public List<Rule> toModelList(List<RuleEntity> entities) {
        if (entities == null) {
            return new ArrayList<>();
        }
        return entities.stream()
                .map(this::toModel)
                .collect(Collectors.toList());
    }
    
    /**
     * 批量转换 Model -> DTO
     */
    public List<RuleDTO> toDTOList(List<Rule> rules) {
        if (rules == null) {
            return new ArrayList<>();
        }
        return rules.stream()
                .map(this::toDTO)
                .collect(Collectors.toList());
    }
}
