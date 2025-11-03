package com.contract.ruleengine.config;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.util.FileCopyUtils;

import java.nio.charset.StandardCharsets;

/**
 * 数据库初始化器
 * 只在数据库为空时执行 SQL 脚本初始化数据
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class DatabaseInitializer implements CommandLineRunner {
    
    private final JdbcTemplate jdbcTemplate;
    
    @org.springframework.beans.factory.annotation.Value("${app.database.auto-init:true}")
    private boolean autoInit;
    
    @Override
    public void run(String... args) throws Exception {
        // 检查是否启用自动初始化
        if (!autoInit) {
            log.info("Database auto-initialization is disabled");
            return;
        }
        
        // 检查数据库是否已初始化
        if (isDatabaseInitialized()) {
            log.info("Database already initialized, skipping initialization scripts");
            return;
        }
        
        log.info("Database not initialized, starting initialization...");
        
        try {
            // 执行 schema.sql（表结构）
            executeScript("schema.sql");
            
            // 执行 data.sql（初始数据）
            executeScript("data.sql");
            
            log.info("Database initialization completed successfully");
        } catch (Exception e) {
            log.error("Database initialization failed", e);
            // 不抛出异常，允许应用继续启动
        }
    }
    
    /**
     * 检查数据库是否已初始化
     * 通过检查 rules 表是否存在且有数据来判断
     */
    private boolean isDatabaseInitialized() {
        try {
            // 检查 rules 表是否存在
            Integer count = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'rules'",
                Integer.class
            );
            
            if (count == null || count == 0) {
                log.debug("Rules table does not exist");
                return false;
            }
            
            // 检查是否有数据
            Integer ruleCount = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM rules",
                Integer.class
            );
            
            log.debug("Found {} rules in database", ruleCount);
            return ruleCount != null && ruleCount > 0;
            
        } catch (Exception e) {
            log.debug("Database check failed, assuming not initialized: {}", e.getMessage());
            return false;
        }
    }
    
    private void executeScript(String scriptPath) {
        try {
            log.info("Executing SQL script: {}", scriptPath);
            
            ClassPathResource resource = new ClassPathResource(scriptPath);
            if (!resource.exists()) {
                log.warn("SQL script not found: {}", scriptPath);
                return;
            }
            
            byte[] bytes = FileCopyUtils.copyToByteArray(resource.getInputStream());
            String sql = new String(bytes, StandardCharsets.UTF_8);
            
            // 分割 SQL 语句（按分号分割，但忽略函数定义中的分号）
            String[] statements = sql.split(";(?=(?:[^']*'[^']*')*[^']*$)");
            
            int executedCount = 0;
            for (String statement : statements) {
                String trimmed = statement.trim();
                if (!trimmed.isEmpty() && !trimmed.startsWith("--")) {
                    try {
                        jdbcTemplate.execute(trimmed);
                        executedCount++;
                    } catch (Exception e) {
                        // 忽略已存在的对象错误
                        if (!e.getMessage().contains("already exists")) {
                            log.warn("Failed to execute statement: {}", e.getMessage());
                        }
                    }
                }
            }
            
            log.info("Executed {} statements from {}", executedCount, scriptPath);
        } catch (Exception e) {
            log.error("Error executing script {}: {}", scriptPath, e.getMessage());
        }
    }
}
