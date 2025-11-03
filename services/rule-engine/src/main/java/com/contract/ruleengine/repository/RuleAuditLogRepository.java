package com.contract.ruleengine.repository;

import com.contract.ruleengine.entity.RuleAuditLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 审计日志数据访问层
 */
@Repository
public interface RuleAuditLogRepository extends JpaRepository<RuleAuditLogEntity, Long> {
    
    /**
     * 根据批次ID查找日志
     */
    List<RuleAuditLogEntity> findByBatchIdOrderByCreatedAtDesc(String batchId);
    
    /**
     * 根据业务ID查找日志
     */
    List<RuleAuditLogEntity> findByBusinessIdOrderByCreatedAtDesc(String businessId);
}
