package com.contract.ruleengine.repository;

import com.contract.ruleengine.entity.RuleExecutionBatchEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * 规则执行批次数据访问层
 */
@Repository
public interface RuleExecutionBatchRepository extends JpaRepository<RuleExecutionBatchEntity, Long> {
    
    /**
     * 根据批次ID查找
     */
    Optional<RuleExecutionBatchEntity> findByBatchId(String batchId);
    
    /**
     * 根据业务ID查找所有批次
     */
    List<RuleExecutionBatchEntity> findByBusinessIdOrderByCreatedAtDesc(String businessId);
    
    /**
     * 根据执行状态查找
     */
    List<RuleExecutionBatchEntity> findByExecutionStatus(String executionStatus);
}
