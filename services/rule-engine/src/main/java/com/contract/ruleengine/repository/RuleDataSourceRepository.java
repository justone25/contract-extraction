package com.contract.ruleengine.repository;

import com.contract.ruleengine.entity.RuleDataSourceEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 规则数据源数据访问层
 */
@Repository
public interface RuleDataSourceRepository extends JpaRepository<RuleDataSourceEntity, Long> {
    
    /**
     * 根据规则ID查找数据源
     */
    List<RuleDataSourceEntity> findByRuleIdOrderBySortOrderAsc(String ruleId);
    
    /**
     * 删除规则的所有数据源
     */
    void deleteByRuleId(String ruleId);
}
