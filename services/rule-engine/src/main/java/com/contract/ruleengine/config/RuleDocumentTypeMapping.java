package com.contract.ruleengine.config;

import java.util.*;

/**
 * 规则与文档类型的映射配置
 * 基于 RULE-FIELDS-MAPPING.md 中的规则-文档类型映射矩阵
 */
public class RuleDocumentTypeMapping {
    
    /**
     * 规则支持的文档类型映射
     * Key: rule_code (如 "R1", "R2")
     * Value: 支持的文档类型列表
     */
    private static final Map<String, Set<String>> RULE_DOCUMENT_TYPE_MAP = new HashMap<>();
    
    /**
     * 当前场景支持的规则范围（R1-R20）
     */
    public static final Set<String> CURRENT_SCENARIO_RULES = Set.of(
            "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10",
            "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"
    );
    
    static {
        // R1-R10: 金额、期限、利率、还款计划规则
        RULE_DOCUMENT_TYPE_MAP.put("R1", Set.of("loan_contract", "loan_voucher"));
        RULE_DOCUMENT_TYPE_MAP.put("R2", Set.of("loan_contract", "loan_voucher"));
        RULE_DOCUMENT_TYPE_MAP.put("R3", Set.of("loan_contract", "loan_voucher"));
        RULE_DOCUMENT_TYPE_MAP.put("R4", Set.of("loan_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R5", Set.of()); // 仅依赖外部系统
        RULE_DOCUMENT_TYPE_MAP.put("R6", Set.of("loan_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R7", Set.of("loan_contract", "loan_voucher"));
        RULE_DOCUMENT_TYPE_MAP.put("R8", Set.of("loan_contract", "withdrawal_application"));
        RULE_DOCUMENT_TYPE_MAP.put("R9", Set.of("loan_contract", "withdrawal_application"));
        RULE_DOCUMENT_TYPE_MAP.put("R10", Set.of("withdrawal_application"));
        
        // R11-R16: 合同编号与文档关联规则
        RULE_DOCUMENT_TYPE_MAP.put("R11", Set.of("loan_contract", "withdrawal_application"));
        RULE_DOCUMENT_TYPE_MAP.put("R12", Set.of("loan_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R13", Set.of("loan_contract", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R14", Set.of("financing_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R15", Set.of("loan_contract", "financing_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R16", Set.of("loan_contract"));
        
        // R17-R20: 担保人与批复一致性规则（当前场景）
        RULE_DOCUMENT_TYPE_MAP.put("R17", Set.of("guarantee_contract", "credit_approval"));
        RULE_DOCUMENT_TYPE_MAP.put("R18", Set.of("guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R19", Set.of("guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R20", Set.of("guarantee_contract"));
        
        // R21-R29: 法律文本之间勾稽关系校验（下一场景，不在当前范围）
        RULE_DOCUMENT_TYPE_MAP.put("R21", Set.of("financing_contract", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R22", Set.of("mortgage_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R23", Set.of("pledge_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R24", Set.of("loan_contract", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R25", Set.of("loan_contract", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R26", Set.of("credit_approval", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R27", Set.of("financing_contract", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R28", Set.of("resolution", "credit_approval", "guarantee_contract"));
        RULE_DOCUMENT_TYPE_MAP.put("R29", Set.of("loan_contract", "credit_approval"));
    }
    
    /**
     * 支持的文档类型列表
     */
    public static final Set<String> SUPPORTED_DOCUMENT_TYPES = Set.of(
            "loan_contract",           // 借款合同
            "guarantee_contract",      // 担保合同（保证）
            "mortgage_contract",       // 抵押合同
            "pledge_contract",         // 质押合同
            "financing_contract",       // 最高额融资合同
            "loan_voucher",           // 借款凭证
            "withdrawal_application",  // 提款申请书
            "resolution",              // 决议
            "credit_approval"          // 授信批复
    );
    
    /**
     * 根据文档类型获取支持的规则代码列表
     * 
     * @param documentType 文档类型
     * @param onlyCurrentScenario 是否只返回当前场景（R1-R20）的规则
     * @return 支持的规则代码列表
     */
    public static List<String> getRulesByDocumentType(String documentType, boolean onlyCurrentScenario) {
        List<String> rules = new ArrayList<>();
        
        for (Map.Entry<String, Set<String>> entry : RULE_DOCUMENT_TYPE_MAP.entrySet()) {
            String ruleCode = entry.getKey();
            Set<String> supportedTypes = entry.getValue();
            
            // 如果设置了只返回当前场景，跳过 R21-R29
            if (onlyCurrentScenario && !CURRENT_SCENARIO_RULES.contains(ruleCode)) {
                continue;
            }
            
            // 如果规则支持该文档类型
            if (supportedTypes.contains(documentType)) {
                rules.add(ruleCode);
            }
        }
        
        // 按规则代码排序
        rules.sort((a, b) -> {
            int numA = Integer.parseInt(a.substring(1));
            int numB = Integer.parseInt(b.substring(1));
            return Integer.compare(numA, numB);
        });
        
        return rules;
    }
    
    /**
     * 根据规则代码获取支持的文档类型列表
     * 
     * @param ruleCode 规则代码（如 "R1"）
     * @return 支持的文档类型列表
     */
    public static Set<String> getDocumentTypesByRule(String ruleCode) {
        return RULE_DOCUMENT_TYPE_MAP.getOrDefault(ruleCode, Collections.emptySet());
    }
    
    /**
     * 检查文档类型是否受支持
     * 
     * @param documentType 文档类型
     * @return 是否支持
     */
    public static boolean isSupportedDocumentType(String documentType) {
        return SUPPORTED_DOCUMENT_TYPES.contains(documentType);
    }
    
    /**
     * 检查规则是否属于当前场景（R1-R20）
     * 
     * @param ruleCode 规则代码
     * @return 是否属于当前场景
     */
    public static boolean isCurrentScenarioRule(String ruleCode) {
        return CURRENT_SCENARIO_RULES.contains(ruleCode);
    }
    
    /**
     * 解析规则代码列表（支持范围格式，如 "R1-R20"）
     * 
     * @param ruleSet 规则集合字符串，可以是：
     *                - "R1-R20" 表示范围
     *                - "R1,R2,R3" 表示列表
     *                - "all" 表示所有规则
     * @param onlyCurrentScenario 是否只返回当前场景的规则
     * @return 解析后的规则代码列表
     */
    public static List<String> parseRuleSet(String ruleSet, boolean onlyCurrentScenario) {
        if (ruleSet == null || ruleSet.trim().isEmpty() || "all".equalsIgnoreCase(ruleSet)) {
            if (onlyCurrentScenario) {
                return new ArrayList<>(CURRENT_SCENARIO_RULES);
            } else {
                return new ArrayList<>(RULE_DOCUMENT_TYPE_MAP.keySet());
            }
        }
        
        List<String> rules = new ArrayList<>();
        String[] parts = ruleSet.split(",");
        
        for (String part : parts) {
            part = part.trim();
            
            // 处理范围格式：R1-R20
            if (part.contains("-")) {
                String[] range = part.split("-");
                if (range.length == 2) {
                    String start = range[0].trim();
                    String end = range[1].trim();
                    
                    if (start.startsWith("R") && end.startsWith("R")) {
                        try {
                            int startNum = Integer.parseInt(start.substring(1));
                            int endNum = Integer.parseInt(end.substring(1));
                            
                            for (int i = startNum; i <= endNum; i++) {
                                String ruleCode = "R" + i;
                                // 如果设置了只返回当前场景，跳过 R21-R29
                                if (onlyCurrentScenario && !CURRENT_SCENARIO_RULES.contains(ruleCode)) {
                                    continue;
                                }
                                if (RULE_DOCUMENT_TYPE_MAP.containsKey(ruleCode)) {
                                    rules.add(ruleCode);
                                }
                            }
                        } catch (NumberFormatException e) {
                            // 忽略无效的范围格式
                        }
                    }
                }
            } else {
                // 单个规则代码
                if (RULE_DOCUMENT_TYPE_MAP.containsKey(part)) {
                    // 如果设置了只返回当前场景，跳过 R21-R29
                    if (onlyCurrentScenario && !CURRENT_SCENARIO_RULES.contains(part)) {
                        continue;
                    }
                    rules.add(part);
                }
            }
        }
        
        return rules;
    }
}

