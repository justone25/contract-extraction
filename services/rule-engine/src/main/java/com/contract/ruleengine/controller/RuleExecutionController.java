package com.contract.ruleengine.controller;

import com.contract.ruleengine.dto.RuleExecutionSummary;
import com.contract.ruleengine.dto.RuleTestRequest;
import com.contract.ruleengine.service.RuleExecutionAggregationService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * 规则执行控制器
 */
@Slf4j
@RestController
@RequestMapping("/api/execution")
@RequiredArgsConstructor
public class RuleExecutionController {
    
    private final RuleExecutionAggregationService aggregationService;
    
    /**
     * 执行所有规则并返回汇总结果
     */
    @PostMapping("/execute-all")
    public ResponseEntity<RuleExecutionSummary> executeAllRules(@RequestBody RuleTestRequest request) {
        log.info("Executing all rules for business_id: {}", request.getBusinessId());
        
        try {
            RuleExecutionSummary summary = aggregationService.executeAllRulesAndAggregate(request);
            return ResponseEntity.ok(summary);
        } catch (Exception e) {
            log.error("Failed to execute rules", e);
            return ResponseEntity.internalServerError().build();
        }
    }
    
    /**
     * 获取执行结果汇总
     */
    @GetMapping("/summary/{batchId}")
    public ResponseEntity<RuleExecutionSummary> getExecutionSummary(@PathVariable String batchId) {
        log.info("Getting execution summary for batch: {}", batchId);
        
        try {
            RuleExecutionSummary summary = aggregationService.getExecutionSummary(batchId);
            return ResponseEntity.ok(summary);
        } catch (Exception e) {
            log.error("Failed to get execution summary", e);
            return ResponseEntity.notFound().build();
        }
    }
    
    /**
     * 获取业务单据的执行历史
     */
    @GetMapping("/history/{businessId}")
    public ResponseEntity<List<RuleExecutionSummary>> getExecutionHistory(@PathVariable String businessId) {
        log.info("Getting execution history for business_id: {}", businessId);
        
        try {
            List<RuleExecutionSummary> history = aggregationService.getExecutionHistory(businessId);
            return ResponseEntity.ok(history);
        } catch (Exception e) {
            log.error("Failed to get execution history", e);
            return ResponseEntity.internalServerError().build();
        }
    }
}
