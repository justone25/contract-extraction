package com.contract.ruleengine.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.transaction.annotation.EnableTransactionManagement;

/**
 * 数据库配置
 */
@Configuration
@EnableJpaRepositories(basePackages = "com.contract.ruleengine.repository")
@EnableTransactionManagement
public class DatabaseConfig {
    // 使用默认配置
}
