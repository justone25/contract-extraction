package com.contract.ruleengine.service;

import com.contract.ruleengine.config.RuleDocumentTypeMapping;
import com.contract.ruleengine.entity.RuleChangeLogEntity;
import com.contract.ruleengine.entity.RuleDataSourceEntity;
import com.contract.ruleengine.entity.RuleEntity;
import com.contract.ruleengine.mapper.RuleMapper;
import com.contract.ruleengine.model.Rule;
import com.contract.ruleengine.repository.RuleChangeLogRepository;
import com.contract.ruleengine.repository.RuleDataSourceRepository;
import com.contract.ruleengine.repository.RuleRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Collectors;

/**
 * 规则管理服务
 * 负责规则的 CRUD 操作、缓存管理和变更日志
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class RuleService {

    private final RuleRepository ruleRepository;
    private final RuleDataSourceRepository dataSourceRepository;
    private final RuleChangeLogRepository changeLogRepository;
    private final RuleMapper ruleMapper;
    private final ObjectMapper objectMapper;

    // 规则缓存（使用 ConcurrentHashMap 保证线程安全）
    private final Map<String, Rule> ruleCache = new ConcurrentHashMap<>();

    /**
     * 启动时加载所有规则到缓存
     */
    @EventListener(ApplicationReadyEvent.class)
    @Transactional(readOnly = true)
    public void init() {
        log.info("Loading rules from database on application startup...");
        loadRulesFromDatabase();
    }

    /**
     * 从数据库加载所有规则到缓存
     */
    @Transactional(readOnly = true)
    public void loadRulesFromDatabase() {
        log.info("Reloading rules from database...");

        List<RuleEntity> entities = ruleRepository.findAll();

        ruleCache.clear();
        for (RuleEntity entity : entities) {
            // 强制加载数据源（触发懒加载）
            entity.getDataSources().size();
            Rule rule = ruleMapper.toModel(entity);
            ruleCache.put(rule.getRuleId(), rule);
        }

        log.info("Reloaded {} rules from database", ruleCache.size());
    }

    /**
     * 获取所有规则
     */
    public List<Rule> getAllRules() {
        return new ArrayList<>(ruleCache.values());
    }

    /**
     * 获取启用的规则（按优先级排序）
     */
    public List<Rule> getEnabledRules() {
        return ruleCache.values().stream()
                .filter(Rule::isEnabled)
                .sorted(Comparator.comparingInt(Rule::getPriority))
                .collect(Collectors.toList());
    }

    /**
     * 根据 ID 获取规则
     */
    public Rule getRule(String ruleId) {
        return ruleCache.get(ruleId);
    }

    /**
     * 根据严重级别获取规则
     */
    public List<Rule> getRulesBySeverity(String severity) {
        return ruleCache.values().stream()
                .filter(rule -> severity.equals(rule.getSeverity()))
                .sorted(Comparator.comparingInt(Rule::getPriority))
                .collect(Collectors.toList());
    }

    /**
     * 搜索规则（按关键词）
     */
    public List<Rule> searchRules(String keyword) {
        if (keyword == null || keyword.trim().isEmpty()) {
            return getAllRules();
        }

        String lowerKeyword = keyword.toLowerCase();
        return ruleCache.values().stream()
                .filter(rule -> rule.getName().toLowerCase().contains(lowerKeyword) ||
                        (rule.getDescription() != null && rule.getDescription().toLowerCase().contains(lowerKeyword)) ||
                        rule.getRuleId().toLowerCase().contains(lowerKeyword))
                .sorted(Comparator.comparingInt(Rule::getPriority))
                .collect(Collectors.toList());
    }

    /**
     * 根据文档类型获取支持的规则
     * 
     * @param documentType        文档类型
     * @param onlyCurrentScenario 是否只返回当前场景（R1-R20）的规则
     * @return 支持的规则列表
     */
    public List<Rule> getRulesByDocumentType(String documentType, boolean onlyCurrentScenario) {
        // 检查文档类型是否受支持
        if (!RuleDocumentTypeMapping.isSupportedDocumentType(documentType)) {
            log.warn("Unsupported document type: {}", documentType);
            return Collections.emptyList();
        }

        // 获取该文档类型支持的规则代码列表
        List<String> supportedRuleCodes = RuleDocumentTypeMapping.getRulesByDocumentType(
                documentType, onlyCurrentScenario);

        if (supportedRuleCodes.isEmpty()) {
            log.warn("No rules found for document type: {}", documentType);
            return Collections.emptyList();
        }

        // 从缓存中获取对应的规则（需要通过 rule_code 匹配）
        // 注意：需要从数据库查询 rule_code，因为缓存中的 Rule 对象可能没有 rule_code
        List<RuleEntity> entities = ruleRepository.findAll();
        Set<String> supportedRuleIds = new HashSet<>();

        for (RuleEntity entity : entities) {
            if (entity.getRuleCode() != null && supportedRuleCodes.contains(entity.getRuleCode())) {
                supportedRuleIds.add(entity.getRuleId());
            }
        }

        // 从缓存中获取规则
        return ruleCache.values().stream()
                .filter(rule -> supportedRuleIds.contains(rule.getRuleId()))
                .filter(Rule::isEnabled)
                .sorted(Comparator.comparingInt(Rule::getPriority))
                .collect(Collectors.toList());
    }

    /**
     * 根据规则代码列表获取规则
     * 
     * @param ruleCodes 规则代码列表（如 ["R1", "R2", "R3"]）
     * @return 规则列表
     */
    public List<Rule> getRulesByCodes(List<String> ruleCodes) {
        if (ruleCodes == null || ruleCodes.isEmpty()) {
            return Collections.emptyList();
        }

        // 从数据库查询 rule_code 对应的 rule_id
        List<RuleEntity> entities = ruleRepository.findAll();
        Set<String> ruleIds = new HashSet<>();

        for (RuleEntity entity : entities) {
            if (entity.getRuleCode() != null && ruleCodes.contains(entity.getRuleCode())) {
                ruleIds.add(entity.getRuleId());
            }
        }

        // 从缓存中获取规则
        return ruleCache.values().stream()
                .filter(rule -> ruleIds.contains(rule.getRuleId()))
                .filter(Rule::isEnabled)
                .sorted(Comparator.comparingInt(Rule::getPriority))
                .collect(Collectors.toList());
    }

    /**
     * 根据规则代码范围获取规则（如 "R1-R20"）
     * 
     * @param ruleSet             规则集合字符串，支持 "R1-R20" 或 "R1,R2,R3" 或 "all"
     * @param onlyCurrentScenario 是否只返回当前场景（R1-R20）的规则
     * @return 规则列表
     */
    public List<Rule> getRulesByRuleSet(String ruleSet, boolean onlyCurrentScenario) {
        List<String> ruleCodes = RuleDocumentTypeMapping.parseRuleSet(ruleSet, onlyCurrentScenario);
        return getRulesByCodes(ruleCodes);
    }

    /**
     * 创建新规则
     */
    @Transactional
    public Rule createRule(Rule rule, String operator) {
        // 检查规则 ID 是否已存在
        if (ruleRepository.existsByRuleId(rule.getRuleId())) {
            throw new IllegalArgumentException("Rule ID already exists: " + rule.getRuleId());
        }

        // 设置创建信息
        rule.setCreatedBy(operator);
        rule.setCreatedAt(LocalDateTime.now());
        rule.setUpdatedAt(LocalDateTime.now());

        // 保存到数据库
        RuleEntity entity = ruleMapper.toEntity(rule);
        entity = ruleRepository.save(entity);

        // 记录变更日志
        logChange(rule.getRuleId(), "CREATE", null, rule, operator, "创建新规则");

        // 更新缓存
        Rule savedRule = ruleMapper.toModel(entity);
        ruleCache.put(savedRule.getRuleId(), savedRule);

        log.info("Created rule: {} by {}", rule.getRuleId(), operator);
        return savedRule;
    }

    /**
     * 更新规则
     */
    @Transactional
    public Rule updateRule(String ruleId, Rule updatedRule, String operator) {
        RuleEntity entity = ruleRepository.findByRuleId(ruleId)
                .orElseThrow(() -> new IllegalArgumentException("Rule not found: " + ruleId));

        Rule oldRule = ruleMapper.toModel(entity);

        // 更新实体
        entity.setRuleName(updatedRule.getName());
        entity.setDescription(updatedRule.getDescription());
        entity.setPriority(updatedRule.getPriority());
        entity.setSeverity(updatedRule.getSeverity());
        entity.setEnabled(updatedRule.isEnabled());
        entity.setValidationLogic(updatedRule.getValidationLogic());
        entity.setErrorMessage(updatedRule.getErrorMessage());
        entity.setRemedySuggestion(updatedRule.getRemedySuggestion());
        entity.setUpdatedBy(operator);
        entity.setUpdatedAt(LocalDateTime.now());

        // 更新数据源（先删除旧的，再添加新的）
        dataSourceRepository.deleteByRuleId(ruleId);
        if (updatedRule.getDataSources() != null) {
            List<RuleDataSourceEntity> newDataSources = updatedRule.getDataSources().stream()
                    .map(ds -> {
                        RuleDataSourceEntity dsEntity = new RuleDataSourceEntity();
                        dsEntity.setRuleId(ruleId);
                        dsEntity.setSourceType(ds.getSourceType());
                        dsEntity.setFieldName(ds.getFieldName());
                        dsEntity.setAlias(ds.getAlias());
                        dsEntity.setSystemName(ds.getSystemName());
                        dsEntity.setMethodName(ds.getMethodName());
                        dsEntity.setParams(ds.getParams());
                        dsEntity.setExtractField(ds.getExtractField());
                        dsEntity.setSortOrder(ds.getSortOrder());
                        return dsEntity;
                    })
                    .collect(Collectors.toList());
            entity.setDataSources(newDataSources);
        }

        entity = ruleRepository.save(entity);

        // 记录变更日志
        logChange(ruleId, "UPDATE", oldRule, updatedRule, operator, "更新规则");

        // 更新缓存
        Rule savedRule = ruleMapper.toModel(entity);
        ruleCache.put(ruleId, savedRule);

        log.info("Updated rule: {} by {}", ruleId, operator);
        return savedRule;
    }

    /**
     * 删除规则
     */
    @Transactional
    public void deleteRule(String ruleId, String operator) {
        RuleEntity entity = ruleRepository.findByRuleId(ruleId)
                .orElseThrow(() -> new IllegalArgumentException("Rule not found: " + ruleId));

        Rule oldRule = ruleMapper.toModel(entity);

        // 记录变更日志
        logChange(ruleId, "DELETE", oldRule, null, operator, "删除规则");

        // 从数据库删除
        ruleRepository.delete(entity);

        // 从缓存删除
        ruleCache.remove(ruleId);

        log.info("Deleted rule: {} by {}", ruleId, operator);
    }

    /**
     * 启用/禁用规则
     */
    @Transactional
    public void toggleRule(String ruleId, boolean enabled, String operator) {
        RuleEntity entity = ruleRepository.findByRuleId(ruleId)
                .orElseThrow(() -> new IllegalArgumentException("Rule not found: " + ruleId));

        entity.setEnabled(enabled);
        entity.setUpdatedBy(operator);
        entity.setUpdatedAt(LocalDateTime.now());
        ruleRepository.save(entity);

        // 记录变更日志
        String action = enabled ? "ENABLE" : "DISABLE";
        logChange(ruleId, action, null, null, operator, action + " rule");

        // 更新缓存
        Rule rule = ruleCache.get(ruleId);
        if (rule != null) {
            rule.setEnabled(enabled);
            rule.setUpdatedBy(operator);
            rule.setUpdatedAt(LocalDateTime.now());
        }

        log.info("{} rule: {} by {}", action, ruleId, operator);
    }

    /**
     * 获取规则变更历史
     */
    public List<RuleChangeLogEntity> getRuleHistory(String ruleId) {
        return changeLogRepository.findByRuleIdOrderByChangedAtDesc(ruleId);
    }

    /**
     * 获取规则统计信息
     */
    public Map<String, Object> getStatistics() {
        Map<String, Object> stats = new HashMap<>();

        List<Rule> allRules = getAllRules();
        stats.put("total_rules", allRules.size());

        long enabledCount = allRules.stream().filter(Rule::isEnabled).count();
        stats.put("enabled_rules", enabledCount);
        stats.put("disabled_rules", allRules.size() - enabledCount);

        // 按严重级别统计
        Map<String, Long> bySeverity = allRules.stream()
                .collect(Collectors.groupingBy(Rule::getSeverity, Collectors.counting()));
        stats.put("by_severity", bySeverity);

        // 按优先级范围统计
        long highPriority = allRules.stream().filter(r -> r.getPriority() <= 10).count();
        long mediumPriority = allRules.stream().filter(r -> r.getPriority() > 10 && r.getPriority() <= 20).count();
        long lowPriority = allRules.stream().filter(r -> r.getPriority() > 20).count();

        Map<String, Long> byPriority = new HashMap<>();
        byPriority.put("high", highPriority);
        byPriority.put("medium", mediumPriority);
        byPriority.put("low", lowPriority);
        stats.put("by_priority", byPriority);

        return stats;
    }

    /**
     * 记录变更日志
     */
    private void logChange(String ruleId, String action, Rule oldValue, Rule newValue, String operator, String reason) {
        try {
            RuleChangeLogEntity log = new RuleChangeLogEntity();
            log.setRuleId(ruleId);
            log.setAction(action);
            log.setOldValue(oldValue != null ? objectMapper.valueToTree(oldValue) : null);
            log.setNewValue(newValue != null ? objectMapper.valueToTree(newValue) : null);
            log.setChangedBy(operator);
            log.setChangedAt(LocalDateTime.now());
            log.setChangeReason(reason);
            changeLogRepository.save(log);
        } catch (Exception e) {
            log.error("Failed to log rule change: {}", e.getMessage(), e);
        }
    }
}
