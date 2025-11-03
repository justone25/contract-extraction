package com.contract.ruleengine.repository;

import com.contract.ruleengine.entity.RuleChangeLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 规则变更日志数据访问层
 */
@Repository
public interface RuleChangeLogRepository extends JpaRepository<RuleChangeLogEntity, Long> {
    
    /**
     * 根据规则ID查找变更日志
     */
    List<RuleChangeLogEntity> findByRuleIdOrderByChangedAtDesc(String ruleId);
    
    /**
     * 根据时间范围查找变更日志
     */
    List<RuleChangeLogEntity> findByChangedAtBetweenOrderByChangedAtDesc(
            LocalDateTime startTime, LocalDateTime endTime);
    
    /**
     * 根据操作人查找变更日志
     */
    List<RuleChangeLogEntity> findByChangedByOrderByChangedAtDesc(String changedBy);
}
