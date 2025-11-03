package com.contract.ruleengine.service;

import com.contract.ruleengine.dto.RuleExecutionSummary;
import com.contract.ruleengine.dto.RuleTestRequest;
import com.contract.ruleengine.dto.RuleTestResult;
import com.contract.ruleengine.entity.RuleAuditLogEntity;
import com.contract.ruleengine.entity.RuleExecutionBatchEntity;
import com.contract.ruleengine.entity.RuleExecutionResultEntity;
import com.contract.ruleengine.model.Rule;
import com.contract.ruleengine.repository.RuleAuditLogRepository;
import com.contract.ruleengine.repository.RuleExecutionBatchRepository;
import com.contract.ruleengine.repository.RuleExecutionResultRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.*;
import java.util.stream.Collectors;

/**
 * 规则执行结果汇总服务
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class RuleExecutionAggregationService {

    private final RuleService ruleService;
    private final RuleExecutionService ruleExecutionService;
    private final RuleExecutionBatchRepository batchRepository;
    private final RuleExecutionResultRepository resultRepository;
    private final RuleAuditLogRepository auditLogRepository;

    /**
     * 执行所有规则并汇总结果
     */
    public RuleExecutionSummary executeAllRulesAndAggregate(RuleTestRequest request) {
        return executeRulesBySet(request, null, true);
    }

    /**
     * 根据规则集合执行规则并汇总结果
     * 
     * @param request             规则测试请求
     * @param ruleSet             规则集合字符串，支持 "R1-R20" 或 "R1,R2,R3" 或 "all"，为 null
     *                            时执行所有规则
     * @param onlyCurrentScenario 是否只返回当前场景（R1-R20）的规则（当 ruleSet 为 null 时有效）
     * @return 规则执行汇总结果
     */
    public RuleExecutionSummary executeRulesBySet(RuleTestRequest request, String ruleSet,
            boolean onlyCurrentScenario) {
        String batchId = generateBatchId();
        LocalDateTime startTime = LocalDateTime.now();

        log.info("Starting rule execution batch: {}, business_id: {}, rule_set: {}",
                batchId, request.getBusinessId(), ruleSet);

        // 创建审计日志
        createAuditLog(batchId, request.getBusinessId(), "execute_rules", "info",
                Map.of("request", request, "rule_set", ruleSet != null ? ruleSet : "all"));

        try {
            // 获取要执行的规则
            List<Rule> rules;
            if (ruleSet != null && !ruleSet.trim().isEmpty()) {
                // 使用指定的规则集合
                rules = ruleService.getRulesByRuleSet(ruleSet, onlyCurrentScenario);
                log.info("Executing {} rules from rule_set: {}", rules.size(), ruleSet);
            } else {
                // 执行所有启用的规则（根据 onlyCurrentScenario 过滤）
                if (onlyCurrentScenario) {
                    rules = ruleService.getRulesByRuleSet("R1-R20", true);
                } else {
                    rules = ruleService.getEnabledRules();
                }
                log.info("Executing {} rules (onlyCurrentScenario: {})", rules.size(), onlyCurrentScenario);
            }

            // 创建批次记录
            RuleExecutionBatchEntity batch = createBatch(batchId, request.getBusinessId(),
                    request.getDocumentType(), rules.size(), startTime);

            // 执行所有规则
            List<RuleTestResult> results = new ArrayList<>();
            int passedCount = 0;
            int warningCount = 0;
            int errorCount = 0;

            for (Rule rule : rules) {
                try {
                    RuleTestResult result = ruleExecutionService.testRule(rule.getRuleId(), request);
                    results.add(result);

                    // 保存规则执行结果
                    saveRuleResult(batchId, rule, result, request.getBusinessId());

                    // 统计结果
                    if (result.isPassed()) {
                        passedCount++;
                    } else {
                        if ("warning".equalsIgnoreCase(rule.getSeverity())) {
                            warningCount++;
                        } else {
                            errorCount++;
                        }
                    }
                } catch (Exception e) {
                    log.error("Failed to execute rule: {}", rule.getRuleId(), e);
                    errorCount++;

                    // 创建失败结果
                    RuleTestResult failedResult = RuleTestResult.builder()
                            .ruleId(rule.getRuleId())
                            .ruleName(rule.getName())
                            .passed(false)
                            .message("规则执行异常")
                            .errorMessage(e.getMessage())
                            .executionTime(LocalDateTime.now())
                            .build();
                    results.add(failedResult);

                    saveRuleResult(batchId, rule, failedResult, request.getBusinessId());
                }
            }

            // 更新批次统计
            LocalDateTime endTime = LocalDateTime.now();
            long durationMs = java.time.Duration.between(startTime, endTime).toMillis();

            // 直接更新已有的 batch 对象
            batch.setPassedRules(passedCount);
            batch.setWarningRules(warningCount);
            batch.setErrorRules(errorCount);
            batch.setExecutionStatus("completed");
            batch.setEndTime(endTime);
            batch.setDurationMs(durationMs);
            batchRepository.save(batch);

            // 创建审计日志
            createAuditLog(batchId, request.getBusinessId(), "execution_completed", "info",
                    Map.of("total", rules.size(), "passed", passedCount,
                            "warning", warningCount, "error", errorCount));

            log.info("Completed rule execution batch: {}, total: {}, passed: {}, warning: {}, error: {}",
                    batchId, rules.size(), passedCount, warningCount, errorCount);

            // 构建汇总结果
            return RuleExecutionSummary.builder()
                    .batchId(batchId)
                    .businessId(request.getBusinessId())
                    .documentType(request.getDocumentType())
                    .totalRules(rules.size())
                    .passedRules(passedCount)
                    .warningRules(warningCount)
                    .errorRules(errorCount)
                    .executionStatus("completed")
                    .startTime(startTime)
                    .endTime(endTime)
                    .durationMs(durationMs)
                    .executedBy(request.getExecutedBy())
                    .results(results)
                    .build();

        } catch (Exception e) {
            log.error("Failed to execute rule batch: {}", batchId, e);

            // 更新批次状态为失败
            batchRepository.findByBatchId(batchId).ifPresent(batch -> {
                batch.setExecutionStatus("failed");
                batch.setEndTime(LocalDateTime.now());
                batchRepository.save(batch);
            });

            // 创建审计日志
            createAuditLog(batchId, request.getBusinessId(), "execution_failed", "error",
                    Map.of("error", e.getMessage()));

            throw new RuntimeException("规则执行批次失败: " + e.getMessage(), e);
        }
    }

    /**
     * 获取执行结果汇总
     */
    public RuleExecutionSummary getExecutionSummary(String batchId) {
        RuleExecutionBatchEntity batch = batchRepository.findByBatchId(batchId)
                .orElseThrow(() -> new RuntimeException("批次不存在: " + batchId));

        List<RuleExecutionResultEntity> resultEntities = resultRepository.findByBatchId(batchId);

        List<RuleTestResult> results = resultEntities.stream()
                .map(this::convertToRuleTestResult)
                .collect(Collectors.toList());

        return RuleExecutionSummary.builder()
                .batchId(batch.getBatchId())
                .businessId(batch.getBusinessId())
                .documentType(batch.getDocumentType())
                .totalRules(batch.getTotalRules())
                .passedRules(batch.getPassedRules())
                .warningRules(batch.getWarningRules())
                .errorRules(batch.getErrorRules())
                .executionStatus(batch.getExecutionStatus())
                .startTime(batch.getStartTime())
                .endTime(batch.getEndTime())
                .durationMs(batch.getDurationMs())
                .executedBy(batch.getExecutedBy())
                .results(results)
                .build();
    }

    /**
     * 获取业务单据的所有执行历史
     */
    public List<RuleExecutionSummary> getExecutionHistory(String businessId) {
        List<RuleExecutionBatchEntity> batches = batchRepository.findByBusinessIdOrderByCreatedAtDesc(businessId);

        return batches.stream()
                .map(batch -> RuleExecutionSummary.builder()
                        .batchId(batch.getBatchId())
                        .businessId(batch.getBusinessId())
                        .documentType(batch.getDocumentType())
                        .totalRules(batch.getTotalRules())
                        .passedRules(batch.getPassedRules())
                        .warningRules(batch.getWarningRules())
                        .errorRules(batch.getErrorRules())
                        .executionStatus(batch.getExecutionStatus())
                        .startTime(batch.getStartTime())
                        .endTime(batch.getEndTime())
                        .durationMs(batch.getDurationMs())
                        .executedBy(batch.getExecutedBy())
                        .build())
                .collect(Collectors.toList());
    }

    /**
     * 生成批次ID
     */
    private String generateBatchId() {
        return "BATCH_" + System.currentTimeMillis() + "_" + UUID.randomUUID().toString().substring(0, 8);
    }

    /**
     * 创建批次记录
     */
    private RuleExecutionBatchEntity createBatch(String batchId, String businessId,
            String documentType, int totalRules,
            LocalDateTime startTime) {
        RuleExecutionBatchEntity batch = new RuleExecutionBatchEntity();
        batch.setBatchId(batchId);
        batch.setBusinessId(businessId);
        batch.setDocumentType(documentType);
        batch.setTotalRules(totalRules);
        batch.setExecutionStatus("running");
        batch.setStartTime(startTime);
        return batchRepository.save(batch);
    }

    /**
     * 保存规则执行结果
     */
    private void saveRuleResult(String batchId, Rule rule, RuleTestResult result, String businessId) {
        RuleExecutionResultEntity entity = new RuleExecutionResultEntity();
        entity.setBatchId(batchId);
        entity.setRuleId(result.getRuleId());
        entity.setRuleCode(rule.getRuleId());
        entity.setRuleName(result.getRuleName());
        entity.setBusinessId(businessId);
        entity.setPassed(result.isPassed());
        entity.setSeverity(rule.getSeverity());
        entity.setErrorMessage(result.getErrorMessage());
        entity.setRemedySuggestion(result.getRemedySuggestion());
        entity.setExecutionTime(result.getExecutionTime());
        entity.setExecutionDurationMs(result.getExecutionDuration());

        if (result.getDetails() != null) {
            entity.setInputData(result.getDetails().getInputData());
            entity.setDataSourceValues(result.getDetails().getDataSourceValues());
            entity.setValidationLogic(result.getDetails().getValidationLogic());

            // Convert expression result to Boolean
            Object exprResult = result.getDetails().getExpressionResult();
            if (exprResult instanceof Boolean) {
                entity.setExpressionResult((Boolean) exprResult);
            }

            entity.setExecutionSteps(result.getDetails().getExecutionSteps());
        }

        resultRepository.save(entity);
    }

    /**
     * 创建审计日志
     */
    private void createAuditLog(String batchId, String businessId, String action,
            String actionType, Map<String, Object> details) {
        RuleAuditLogEntity log = new RuleAuditLogEntity();
        log.setBatchId(batchId);
        log.setBusinessId(businessId);
        log.setAction(action);
        log.setActionType(actionType);
        log.setDetails(details);
        auditLogRepository.save(log);
    }

    /**
     * 转换实体为DTO
     */
    @SuppressWarnings("unchecked")
    private RuleTestResult convertToRuleTestResult(RuleExecutionResultEntity entity) {
        RuleTestResult.RuleExecutionDetails details = null;
        if (entity.getInputData() != null || entity.getDataSourceValues() != null) {
            // Convert execution steps from Object to List<String>
            List<String> executionSteps = null;
            if (entity.getExecutionSteps() != null) {
                if (entity.getExecutionSteps() instanceof List) {
                    executionSteps = (List<String>) entity.getExecutionSteps();
                }
            }

            details = RuleTestResult.RuleExecutionDetails.builder()
                    .inputData(entity.getInputData())
                    .dataSourceValues(entity.getDataSourceValues())
                    .validationLogic(entity.getValidationLogic())
                    .expressionResult(entity.getExpressionResult())
                    .executionSteps(executionSteps)
                    .build();
        }

        return RuleTestResult.builder()
                .ruleId(entity.getRuleId())
                .ruleName(entity.getRuleName())
                .passed(entity.getPassed())
                .message(entity.getPassed() ? "规则校验通过" : entity.getErrorMessage())
                .errorMessage(entity.getErrorMessage())
                .remedySuggestion(entity.getRemedySuggestion())
                .executionTime(entity.getExecutionTime())
                .executionDuration(entity.getExecutionDurationMs())
                .details(details)
                .build();
    }
}
