package com.contract.ruleengine.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.client.RestClientException;

import java.util.HashMap;
import java.util.Map;

/**
 * 外部数据源服务
 * 负责调用外部系统（如 mock-data-sources）获取数据
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ExternalDataService {
    
    private final RestTemplate restTemplate;
    
    @Value("${external.mock-data-sources.base-url:http://localhost:8083}")
    private String mockDataSourcesBaseUrl;
    
    /**
     * 获取信贷系统数据
     * 
     * @param businessId 业务编号
     * @param method 方法名（get_quota_info, get_pricing_info, get_contract_info, get_repayment_plan）
     * @return 数据 Map
     */
    public Map<String, Object> getCreditSystemData(String businessId, String method) {
        try {
            String url = mockDataSourcesBaseUrl + "/api/credit-system/" + method + "?business_id=" + businessId;
            log.debug("Calling credit system API: {}", url);
            
            @SuppressWarnings("unchecked")
            Map<String, Object> response = restTemplate.getForObject(url, Map.class);
            
            if (response != null && "success".equals(response.get("status"))) {
                Object data = response.get("data");
                
                // 处理数组返回（如 get_repayment_plan）
                if (data instanceof java.util.List) {
                    @SuppressWarnings("unchecked")
                    java.util.List<Map<String, Object>> dataList = (java.util.List<Map<String, Object>>) data;
                    
                    if (!dataList.isEmpty()) {
                        // 返回第一个元素（通常是首期还款计划）
                        Map<String, Object> firstItem = dataList.get(0);
                        log.debug("Credit system data retrieved (first item from array): {}", firstItem);
                        return firstItem;
                    } else {
                        log.warn("Credit system returned empty array");
                        return new HashMap<>();
                    }
                } else if (data instanceof Map) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> dataMap = (Map<String, Object>) data;
                    log.debug("Credit system data retrieved: {}", dataMap);
                    return dataMap;
                } else {
                    log.warn("Credit system returned unexpected data type: {}", data != null ? data.getClass() : "null");
                    return new HashMap<>();
                }
            } else {
                log.warn("Credit system returned non-success status: {}", response);
                return new HashMap<>();
            }
        } catch (RestClientException e) {
            log.error("Failed to call credit system API: {}", e.getMessage());
            return new HashMap<>();
        }
    }
    
    /**
     * 获取企业信息
     * 
     * @param identifier 企业名称或统一信用代码
     * @return 企业信息 Map
     */
    public Map<String, Object> getEnterpriseInfo(String identifier) {
        try {
            String url = mockDataSourcesBaseUrl + "/api/enterprise-info?identifier=" + identifier;
            log.debug("Calling enterprise info API: {}", url);
            
            @SuppressWarnings("unchecked")
            Map<String, Object> response = restTemplate.getForObject(url, Map.class);
            
            if (response != null && "success".equals(response.get("status"))) {
                @SuppressWarnings("unchecked")
                Map<String, Object> data = (Map<String, Object>) response.get("data");
                log.debug("Enterprise info retrieved: {}", data);
                return data;
            } else {
                log.warn("Enterprise info returned non-success status: {}", response);
                return new HashMap<>();
            }
        } catch (RestClientException e) {
            log.error("Failed to call enterprise info API: {}", e.getMessage());
            return new HashMap<>();
        }
    }
    
    /**
     * 身份核查
     * 
     * @param idNumber 身份证号
     * @param name 姓名
     * @return 核查结果 Map
     */
    public Map<String, Object> checkIdentity(String idNumber, String name) {
        try {
            String url = mockDataSourcesBaseUrl + "/api/identity-check?id_number=" + idNumber + "&name=" + name;
            log.debug("Calling identity check API: {}", url);
            
            @SuppressWarnings("unchecked")
            Map<String, Object> response = restTemplate.getForObject(url, Map.class);
            
            if (response != null && "success".equals(response.get("status"))) {
                @SuppressWarnings("unchecked")
                Map<String, Object> data = (Map<String, Object>) response.get("data");
                log.debug("Identity check result: {}", data);
                return data;
            } else {
                log.warn("Identity check returned non-success status: {}", response);
                return new HashMap<>();
            }
        } catch (RestClientException e) {
            log.error("Failed to call identity check API: {}", e.getMessage());
            return new HashMap<>();
        }
    }
    
    /**
     * 通用外部数据获取方法
     * 
     * @param systemName 系统名称
     * @param method 方法名
     * @param params 参数
     * @return 数据 Map
     */
    public Map<String, Object> getExternalData(String systemName, String method, Map<String, Object> params) {
        switch (systemName.toLowerCase()) {
            case "credit_system":
                String businessId = (String) params.getOrDefault("business_id", "");
                return getCreditSystemData(businessId, method);
                
            case "enterprise_info":
                String identifier = (String) params.getOrDefault("identifier", "");
                return getEnterpriseInfo(identifier);
                
            case "identity_check":
                String idNumber = (String) params.getOrDefault("id_number", "");
                String name = (String) params.getOrDefault("name", "");
                return checkIdentity(idNumber, name);
                
            default:
                log.warn("Unknown external system: {}", systemName);
                return new HashMap<>();
        }
    }
}
