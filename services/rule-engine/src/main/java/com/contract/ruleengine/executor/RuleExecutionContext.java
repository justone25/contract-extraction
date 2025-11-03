package com.contract.ruleengine.executor;

import lombok.Data;

import java.util.HashMap;
import java.util.Map;

/**
 * 规则执行上下文
 * 包含规则执行所需的所有数据
 */
@Data
public class RuleExecutionContext {
    
    /**
     * 业务编号
     */
    private String businessId;
    
    /**
     * 文档 ID
     */
    private String documentId;
    
    /**
     * 合同字段数据
     */
    private Map<String, Object> contractFields;
    
    /**
     * 外部系统数据
     */
    private Map<String, Map<String, Object>> externalData;
    
    /**
     * 额外参数
     */
    private Map<String, Object> parameters;
    
    public RuleExecutionContext() {
        this.contractFields = new HashMap<>();
        this.externalData = new HashMap<>();
        this.parameters = new HashMap<>();
    }
    
    /**
     * 获取合同字段值
     */
    public Object getContractField(String fieldName) {
        return contractFields.get(fieldName);
    }
    
    /**
     * 设置合同字段值
     */
    public void setContractField(String fieldName, Object value) {
        contractFields.put(fieldName, value);
    }
    
    /**
     * 获取外部系统数据
     */
    public Map<String, Object> getExternalData(String source) {
        return externalData.getOrDefault(source, new HashMap<>());
    }
    
    /**
     * 设置外部系统数据
     */
    public void setExternalData(String source, Map<String, Object> data) {
        externalData.put(source, data);
    }
    
    /**
     * 获取参数
     */
    public Object getParameter(String key) {
        return parameters.get(key);
    }
    
    /**
     * 设置参数
     */
    public void setParameter(String key, Object value) {
        parameters.put(key, value);
    }
}
