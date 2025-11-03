package com.contract.ruleengine.repository;

import com.contract.ruleengine.entity.RuleExecutionResultEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 规则执行结果数据访问层
 */
@Repository
public interface RuleExecutionResultRepository extends JpaRepository<RuleExecutionResultEntity, Long> {
    
    /**
     * 根据批次ID查找所有结果
     */
    List<RuleExecutionResultEntity> findByBatchId(String batchId);
    
    /**
     * 根据业务ID查找所有结果
     */
    List<RuleExecutionResultEntity> findByBusinessId(String businessId);
    
    /**
     * 根据批次ID和是否通过查找
     */
    List<RuleExecutionResultEntity> findByBatchIdAndPassed(String batchId, Boolean passed);
}
