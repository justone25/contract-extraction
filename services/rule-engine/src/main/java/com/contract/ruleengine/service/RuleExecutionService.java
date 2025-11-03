package com.contract.ruleengine.service;

import com.contract.ruleengine.dto.RuleTestRequest;
import com.contract.ruleengine.dto.RuleTestResult;
import com.contract.ruleengine.model.Rule;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.expression.Expression;
import org.springframework.expression.ExpressionParser;
import org.springframework.expression.spel.standard.SpelExpressionParser;
import org.springframework.expression.spel.support.StandardEvaluationContext;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.*;

/**
 * 规则执行服务
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class RuleExecutionService {
    
    private final RuleService ruleService;
    private final ExternalDataService externalDataService;
    private final SpelFunctionRegistry functionRegistry;
    private final ExpressionParser parser = new SpelExpressionParser();
    
    /**
     * 测试规则执行
     */
    public RuleTestResult testRule(String ruleId, RuleTestRequest request) {
        long startTime = System.currentTimeMillis();
        LocalDateTime executionTime = LocalDateTime.now();
        
        try {
            // 获取规则
            Rule rule = ruleService.getRule(ruleId);
            if (rule == null) {
                return buildErrorResult(ruleId, "规则不存在", startTime, executionTime);
            }
            
            if (!rule.isEnabled()) {
                return buildErrorResult(ruleId, "规则已禁用", startTime, executionTime);
            }
            
            // 准备执行上下文
            Map<String, Object> contextData = prepareExecutionContext(rule, request);
            
            // 执行规则
            RuleTestResult.RuleExecutionDetails details = executeRule(rule, contextData, request);
            
            // 构建结果
            return RuleTestResult.builder()
                    .ruleId(ruleId)
                    .ruleName(rule.getName())
                    .passed(details.getExpressionResult() != null && 
                            Boolean.TRUE.equals(details.getExpressionResult()))
                    .message(details.getExpressionResult() != null && 
                            Boolean.TRUE.equals(details.getExpressionResult()) ? 
                            "规则校验通过" : rule.getErrorMessage())
                    .errorMessage(details.getErrorDetails())
                    .remedySuggestion(rule.getRemedySuggestion())
                    .executionTime(executionTime)
                    .executionDuration(System.currentTimeMillis() - startTime)
                    .details(details)
                    .build();
                    
        } catch (Exception e) {
            log.error("Rule execution failed for rule: {}", ruleId, e);
            return buildErrorResult(ruleId, "规则执行异常: " + e.getMessage(), startTime, executionTime);
        }
    }
    
    /**
     * 准备执行上下文
     */
    private Map<String, Object> prepareExecutionContext(Rule rule, RuleTestRequest request) {
        Map<String, Object> context = new HashMap<>();
        List<String> steps = new ArrayList<>();
        
        // 处理数据源
        for (Rule.DataSource dataSource : rule.getDataSources()) {
            Object value = getDataSourceValue(dataSource, request, steps);
            context.put(dataSource.getAlias(), value);
        }
        
        return context;
    }
    
    /**
     * 获取数据源的值
     */
    private Object getDataSourceValue(Rule.DataSource dataSource, RuleTestRequest request, List<String> steps) {
        String sourceType = dataSource.getSourceType();
        String fieldName = dataSource.getFieldName();
        String alias = dataSource.getAlias();
        
        steps.add(String.format("获取数据源 %s (类型: %s, 字段: %s)", alias, sourceType, fieldName));
        
        switch (sourceType.toLowerCase()) {
            case "contract":
                // 从提取的字段中获取值
                Object value = request.getExtractedFields().get(fieldName);
                steps.add(String.format("从合同字段获取 %s = %s", fieldName, value));
                return value;
                
            case "external":
                // 从外部数据或模拟数据中获取值
                if ("mock".equals(request.getTestMode())) {
                    Object mockValue = getMockExternalData(dataSource, request);
                    steps.add(String.format("使用模拟外部数据 %s = %s", alias, mockValue));
                    return mockValue;
                } else {
                    // 调用真实外部系统
                    Object realValue = getRealExternalData(dataSource, request, steps);
                    steps.add(String.format("从外部系统获取 %s = %s", alias, realValue));
                    return realValue;
                }
                
            default:
                steps.add(String.format("未知数据源类型: %s", sourceType));
                return null;
        }
    }
    
    /**
     * 获取模拟的外部数据
     */
    private Object getMockExternalData(Rule.DataSource dataSource, RuleTestRequest request) {
        // 如果请求中提供了外部数据，使用它
        if (request.getExternalData() != null) {
            String systemName = dataSource.getSystemName();
            String extractField = dataSource.getExtractField();
            
            // 首先尝试从系统名称下获取数据
            if (systemName != null && request.getExternalData().containsKey(systemName)) {
                Object systemData = request.getExternalData().get(systemName);
                if (systemData instanceof Map) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> systemMap = (Map<String, Object>) systemData;
                    // 如果指定了提取字段，从系统数据中提取
                    if (extractField != null && systemMap.containsKey(extractField)) {
                        return systemMap.get(extractField);
                    }
                    // 否则返回整个系统数据
                    return systemData;
                }
            }
            
            // 其次尝试直接从 alias 获取
            Object value = request.getExternalData().get(dataSource.getAlias());
            if (value != null) {
                return value;
            }
        }
        
        // 否则生成默认的模拟数据
        String alias = dataSource.getAlias();
        if (alias.contains("amount")) {
            return 1000000; // 默认金额
        } else if (alias.contains("rate")) {
            return 0.045; // 默认利率 4.5%
        } else if (alias.contains("term")) {
            return 360; // 默认期限 360 天
        }
        
        return "mock_value_" + alias;
    }
    
    /**
     * 获取真实的外部数据
     */
    private Object getRealExternalData(Rule.DataSource dataSource, RuleTestRequest request, List<String> steps) {
        String systemName = dataSource.getSystemName();
        String extractField = dataSource.getExtractField();
        
        // 准备参数
        Map<String, Object> params = new HashMap<>();
        params.put("business_id", request.getBusinessId());
        
        // 如果有额外参数，添加进去
        if (dataSource.getParams() != null) {
            params.putAll(dataSource.getParams());
        }
        
        try {
            // 调用外部数据服务
            String method = (String) params.getOrDefault("method", "get_data");
            Map<String, Object> externalData = externalDataService.getExternalData(systemName, method, params);
            
            // 提取指定字段
            if (extractField != null && !extractField.isEmpty()) {
                Object value = externalData.get(extractField);
                steps.add(String.format("从外部系统 %s 提取字段 %s = %s", systemName, extractField, value));
                return value;
            } else {
                steps.add(String.format("从外部系统 %s 获取完整数据", systemName));
                return externalData;
            }
        } catch (Exception e) {
            steps.add(String.format("调用外部系统 %s 失败: %s", systemName, e.getMessage()));
            log.error("Failed to get external data from {}: {}", systemName, e.getMessage());
            return null;
        }
    }
    
    /**
     * 执行规则
     */
    private RuleTestResult.RuleExecutionDetails executeRule(Rule rule, Map<String, Object> contextData, RuleTestRequest request) {
        List<String> steps = new ArrayList<>();
        
        try {
            // 创建 SpEL 上下文
            StandardEvaluationContext spelContext = new StandardEvaluationContext();
            
            // 设置变量
            for (Map.Entry<String, Object> entry : contextData.entrySet()) {
                spelContext.setVariable(entry.getKey(), entry.getValue());
                steps.add(String.format("设置变量 #%s = %s", entry.getKey(), entry.getValue()));
            }
            
            // 注册所有辅助函数
            functionRegistry.registerToContext(spelContext);
            steps.add("注册辅助函数: " + String.join(", ", functionRegistry.getFunctionSignatures().keySet()));
            
            // 解析并执行表达式
            String validationLogic = rule.getValidationLogic();
            steps.add(String.format("执行验证逻辑: %s", validationLogic));
            
            Expression expression = parser.parseExpression(validationLogic);
            Object result = expression.getValue(spelContext);
            
            steps.add(String.format("表达式计算结果: %s", result));
            
            return RuleTestResult.RuleExecutionDetails.builder()
                    .inputData(request.getExtractedFields())
                    .dataSourceValues(contextData)
                    .validationLogic(validationLogic)
                    .expressionResult(result)
                    .executionSteps(steps)
                    .build();
                    
        } catch (Exception e) {
            steps.add(String.format("执行异常: %s", e.getMessage()));
            
            return RuleTestResult.RuleExecutionDetails.builder()
                    .inputData(request.getExtractedFields())
                    .dataSourceValues(contextData)
                    .validationLogic(rule.getValidationLogic())
                    .expressionResult(false)
                    .executionSteps(steps)
                    .errorDetails(e.getMessage())
                    .build();
        }
    }
    
    /**
     * 构建错误结果
     */
    private RuleTestResult buildErrorResult(String ruleId, String errorMessage, long startTime, LocalDateTime executionTime) {
        return RuleTestResult.builder()
                .ruleId(ruleId)
                .ruleName("未知")
                .passed(false)
                .message("执行失败")
                .errorMessage(errorMessage)
                .executionTime(executionTime)
                .executionDuration(System.currentTimeMillis() - startTime)
                .build();
    }
    
}
