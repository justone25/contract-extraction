package com.contract.ruleengine.controller;

import com.contract.ruleengine.dto.RuleDTO;
import com.contract.ruleengine.dto.RuleTestRequest;
import com.contract.ruleengine.dto.RuleTestResult;
import com.contract.ruleengine.entity.RuleChangeLogEntity;
import com.contract.ruleengine.mapper.RuleMapper;
import com.contract.ruleengine.model.Rule;
import com.contract.ruleengine.service.RuleService;
import com.contract.ruleengine.service.RuleExecutionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 规则管理控制器
 * 提供规则的 CRUD 操作 API
 */
@Slf4j
@RestController
@RequestMapping("/api/rules")
@RequiredArgsConstructor
public class RuleManagementController {
    
    private final RuleService ruleService;
    private final RuleMapper ruleMapper;
    private final RuleExecutionService ruleExecutionService;
    
    /**
     * 获取所有规则
     */
    @GetMapping
    public ResponseEntity<List<RuleDTO>> getAllRules(
            @RequestParam(required = false) String severity,
            @RequestParam(required = false) String keyword) {
        
        List<Rule> rules;
        
        if (keyword != null && !keyword.trim().isEmpty()) {
            rules = ruleService.searchRules(keyword);
        } else if (severity != null && !severity.trim().isEmpty()) {
            rules = ruleService.getRulesBySeverity(severity);
        } else {
            rules = ruleService.getAllRules();
        }
        
        List<RuleDTO> dtos = ruleMapper.toDTOList(rules);
        return ResponseEntity.ok(dtos);
    }
    
    /**
     * 获取启用的规则
     */
    @GetMapping("/enabled")
    public ResponseEntity<List<RuleDTO>> getEnabledRules() {
        List<Rule> rules = ruleService.getEnabledRules();
        List<RuleDTO> dtos = ruleMapper.toDTOList(rules);
        return ResponseEntity.ok(dtos);
    }
    
    /**
     * 获取特定规则
     */
    @GetMapping("/{ruleId}")
    public ResponseEntity<RuleDTO> getRule(@PathVariable String ruleId) {
        Rule rule = ruleService.getRule(ruleId);
        if (rule == null) {
            return ResponseEntity.notFound().build();
        }
        return ResponseEntity.ok(ruleMapper.toDTO(rule));
    }
    
    /**
     * 创建新规则
     */
    @PostMapping
    public ResponseEntity<RuleDTO> createRule(
            @RequestBody @Valid RuleDTO ruleDTO,
            @RequestHeader(value = "X-User-Id", defaultValue = "system") String userId) {
        
        try {
            Rule rule = ruleMapper.toModel(ruleDTO);
            Rule created = ruleService.createRule(rule, userId);
            return ResponseEntity.status(HttpStatus.CREATED).body(ruleMapper.toDTO(created));
        } catch (IllegalArgumentException e) {
            log.error("Failed to create rule: {}", e.getMessage());
            return ResponseEntity.badRequest().build();
        }
    }
    
    /**
     * 更新规则
     */
    @PutMapping("/{ruleId}")
    public ResponseEntity<RuleDTO> updateRule(
            @PathVariable String ruleId,
            @RequestBody @Valid RuleDTO ruleDTO,
            @RequestHeader(value = "X-User-Id", defaultValue = "system") String userId) {
        
        try {
            Rule rule = ruleMapper.toModel(ruleDTO);
            Rule updated = ruleService.updateRule(ruleId, rule, userId);
            return ResponseEntity.ok(ruleMapper.toDTO(updated));
        } catch (IllegalArgumentException e) {
            log.error("Failed to update rule: {}", e.getMessage());
            return ResponseEntity.notFound().build();
        }
    }
    
    /**
     * 删除规则
     */
    @DeleteMapping("/{ruleId}")
    public ResponseEntity<Void> deleteRule(
            @PathVariable String ruleId,
            @RequestHeader(value = "X-User-Id", defaultValue = "system") String userId) {
        
        try {
            ruleService.deleteRule(ruleId, userId);
            return ResponseEntity.noContent().build();
        } catch (IllegalArgumentException e) {
            log.error("Failed to delete rule: {}", e.getMessage());
            return ResponseEntity.notFound().build();
        }
    }
    
    /**
     * 启用规则
     */
    @PostMapping("/{ruleId}/enable")
    public ResponseEntity<Map<String, Object>> enableRule(
            @PathVariable String ruleId,
            @RequestHeader(value = "X-User-Id", defaultValue = "system") String userId) {
        
        try {
            ruleService.toggleRule(ruleId, true, userId);
            
            Map<String, Object> response = new HashMap<>();
            response.put("message", "Rule enabled successfully");
            response.put("rule_id", ruleId);
            response.put("enabled", true);
            
            return ResponseEntity.ok(response);
        } catch (IllegalArgumentException e) {
            log.error("Failed to enable rule: {}", e.getMessage());
            return ResponseEntity.notFound().build();
        }
    }
    
    /**
     * 禁用规则
     */
    @PostMapping("/{ruleId}/disable")
    public ResponseEntity<Map<String, Object>> disableRule(
            @PathVariable String ruleId,
            @RequestHeader(value = "X-User-Id", defaultValue = "system") String userId) {
        
        try {
            ruleService.toggleRule(ruleId, false, userId);
            
            Map<String, Object> response = new HashMap<>();
            response.put("message", "Rule disabled successfully");
            response.put("rule_id", ruleId);
            response.put("enabled", false);
            
            return ResponseEntity.ok(response);
        } catch (IllegalArgumentException e) {
            log.error("Failed to disable rule: {}", e.getMessage());
            return ResponseEntity.notFound().build();
        }
    }
    
    /**
     * 重新加载所有规则（从数据库刷新缓存）
     */
    @PostMapping("/reload")
    public ResponseEntity<Map<String, Object>> reloadRules(
            @RequestHeader(value = "X-User-Id", defaultValue = "system") String userId) {
        
        log.info("Reloading rules by user: {}", userId);
        ruleService.loadRulesFromDatabase();
        
        Map<String, Object> response = new HashMap<>();
        response.put("message", "Rules reloaded successfully");
        response.put("total_rules", ruleService.getAllRules().size());
        response.put("enabled_rules", ruleService.getEnabledRules().size());
        response.put("reloaded_by", userId);
        
        return ResponseEntity.ok(response);
    }
    
    /**
     * 获取规则变更历史
     */
    @GetMapping("/{ruleId}/history")
    public ResponseEntity<List<RuleChangeLogEntity>> getRuleHistory(@PathVariable String ruleId) {
        List<RuleChangeLogEntity> history = ruleService.getRuleHistory(ruleId);
        return ResponseEntity.ok(history);
    }
    
    /**
     * 获取规则统计信息
     */
    @GetMapping("/statistics")
    public ResponseEntity<Map<String, Object>> getStatistics() {
        Map<String, Object> stats = ruleService.getStatistics();
        return ResponseEntity.ok(stats);
    }
    
    /**
     * 测试规则执行
     */
    @PostMapping("/{ruleId}/test")
    public ResponseEntity<RuleTestResult> testRule(
            @PathVariable String ruleId,
            @RequestBody RuleTestRequest request) {
        
        log.info("Testing rule: {}, request: {}", ruleId, request);
        
        RuleTestResult result = ruleExecutionService.testRule(ruleId, request);
        return ResponseEntity.ok(result);
    }
    
    /**
     * 测试规则执行（旧版本，保持兼容）
     */
    @PostMapping("/{ruleId}/test-old")
    public ResponseEntity<RuleTestResult> testRuleOld(
            @PathVariable String ruleId,
            @RequestBody RuleTestRequest request) {
        
        log.info("Testing rule: {} with data: {}", ruleId, request.getExtractedFields());
        
        try {
            RuleTestResult result = ruleExecutionService.testRule(ruleId, request);
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            log.error("Failed to test rule: {}", ruleId, e);
            
            RuleTestResult errorResult = RuleTestResult.builder()
                    .ruleId(ruleId)
                    .ruleName("未知")
                    .passed(false)
                    .message("测试执行失败")
                    .errorMessage(e.getMessage())
                    .executionTime(java.time.LocalDateTime.now())
                    .executionDuration(0L)
                    .build();
                    
            return ResponseEntity.ok(errorResult);
        }
    }
}
