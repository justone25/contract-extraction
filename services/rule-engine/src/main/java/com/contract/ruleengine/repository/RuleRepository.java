package com.contract.ruleengine.repository;

import com.contract.ruleengine.entity.RuleEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

/**
 * 规则数据访问层
 */
@Repository
public interface RuleRepository extends JpaRepository<RuleEntity, Long> {
    
    /**
     * 根据规则ID查找
     */
    Optional<RuleEntity> findByRuleId(String ruleId);
    
    /**
     * 检查规则ID是否存在
     */
    boolean existsByRuleId(String ruleId);
    
    /**
     * 查找所有启用的规则
     */
    List<RuleEntity> findByEnabledTrueOrderByPriorityAsc();
    
    /**
     * 根据严重级别查找规则
     */
    List<RuleEntity> findBySeverity(String severity);
    
    /**
     * 根据规则名称模糊查询
     */
    @Query("SELECT r FROM RuleEntity r WHERE r.ruleName LIKE %:keyword% OR r.description LIKE %:keyword%")
    List<RuleEntity> searchByKeyword(String keyword);
    
    /**
     * 删除规则
     */
    void deleteByRuleId(String ruleId);
}
