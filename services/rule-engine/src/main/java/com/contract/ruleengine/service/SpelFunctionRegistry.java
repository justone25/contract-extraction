package com.contract.ruleengine.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.expression.spel.support.StandardEvaluationContext;
import org.springframework.stereotype.Component;

import java.lang.reflect.Method;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.HashMap;
import java.util.Map;

/**
 * SpEL 辅助函数注册中心
 * 统一管理所有可在规则表达式中使用的辅助函数
 */
@Slf4j
@Component
public class SpelFunctionRegistry {
    
    private final Map<String, Method> functions = new HashMap<>();
    
    public SpelFunctionRegistry() {
        registerAllFunctions();
    }
    
    /**
     * 注册所有辅助函数
     */
    private void registerAllFunctions() {
        try {
            // 数值比较函数
            registerFunction("compareAmount", 
                HelperFunctions.class.getDeclaredMethod("compareAmount", Object.class, Object.class, double.class));
            
            // 日期比较函数
            registerFunction("compareDate",
                HelperFunctions.class.getDeclaredMethod("compareDate", String.class, String.class));
            
            // 日期范围检查函数
            registerFunction("isDateInRange",
                HelperFunctions.class.getDeclaredMethod("isDateInRange", String.class, String.class, String.class));
            
            // 日期差值计算函数
            registerFunction("daysBetween",
                HelperFunctions.class.getDeclaredMethod("daysBetween", String.class, String.class));
            
            // 字符串匹配函数
            registerFunction("matches",
                HelperFunctions.class.getDeclaredMethod("matches", String.class, String.class));
            
            // 字符串包含函数
            registerFunction("contains",
                HelperFunctions.class.getDeclaredMethod("contains", String.class, String.class));
            
            // 列表包含所有元素检查函数
            registerFunction("listContainsAll",
                HelperFunctions.class.getDeclaredMethod("listContainsAll", Object.class, Object.class));
            
            log.info("Registered {} SpEL helper functions", functions.size());
            
        } catch (NoSuchMethodException e) {
            log.error("Failed to register SpEL functions", e);
        }
    }
    
    /**
     * 注册单个函数
     */
    private void registerFunction(String name, Method method) {
        functions.put(name, method);
        log.debug("Registered function: {}", name);
    }
    
    /**
     * 将所有函数注册到 SpEL 上下文
     */
    public void registerToContext(StandardEvaluationContext context) {
        for (Map.Entry<String, Method> entry : functions.entrySet()) {
            try {
                context.registerFunction(entry.getKey(), entry.getValue());
            } catch (Exception e) {
                log.error("Failed to register function {} to context", entry.getKey(), e);
            }
        }
    }
    
    /**
     * 获取所有已注册的函数名称
     */
    public Map<String, String> getFunctionSignatures() {
        Map<String, String> signatures = new HashMap<>();
        for (Map.Entry<String, Method> entry : functions.entrySet()) {
            Method method = entry.getValue();
            StringBuilder sig = new StringBuilder(entry.getKey()).append("(");
            Class<?>[] paramTypes = method.getParameterTypes();
            for (int i = 0; i < paramTypes.length; i++) {
                sig.append(paramTypes[i].getSimpleName());
                if (i < paramTypes.length - 1) {
                    sig.append(", ");
                }
            }
            sig.append(")");
            signatures.put(entry.getKey(), sig.toString());
        }
        return signatures;
    }
    
    /**
     * 辅助函数实现类
     */
    public static class HelperFunctions {
        
        /**
         * 比较两个金额是否在容差范围内相等
         * 
         * @param amount1 金额1
         * @param amount2 金额2
         * @param tolerance 容差
         * @return 是否相等
         */
        public static boolean compareAmount(Object amount1, Object amount2, double tolerance) {
            if (amount1 == null || amount2 == null) {
                return false;
            }
            
            try {
                double a1 = Double.parseDouble(amount1.toString());
                double a2 = Double.parseDouble(amount2.toString());
                return Math.abs(a1 - a2) <= tolerance;
            } catch (NumberFormatException e) {
                return false;
            }
        }
        
        /**
         * 比较两个日期是否相等
         * 
         * @param date1 日期1 (格式: yyyy-MM-dd)
         * @param date2 日期2 (格式: yyyy-MM-dd)
         * @return 是否相等
         */
        public static boolean compareDate(String date1, String date2) {
            if (date1 == null || date2 == null) {
                return false;
            }
            
            try {
                LocalDate d1 = LocalDate.parse(date1, DateTimeFormatter.ISO_LOCAL_DATE);
                LocalDate d2 = LocalDate.parse(date2, DateTimeFormatter.ISO_LOCAL_DATE);
                return d1.equals(d2);
            } catch (Exception e) {
                return false;
            }
        }
        
        /**
         * 检查日期是否在指定范围内
         * 
         * @param date 要检查的日期
         * @param startDate 起始日期
         * @param endDate 结束日期
         * @return 是否在范围内
         */
        public static boolean isDateInRange(String date, String startDate, String endDate) {
            if (date == null || startDate == null || endDate == null) {
                return false;
            }
            
            try {
                LocalDate d = LocalDate.parse(date, DateTimeFormatter.ISO_LOCAL_DATE);
                LocalDate start = LocalDate.parse(startDate, DateTimeFormatter.ISO_LOCAL_DATE);
                LocalDate end = LocalDate.parse(endDate, DateTimeFormatter.ISO_LOCAL_DATE);
                
                return !d.isBefore(start) && !d.isAfter(end);
            } catch (Exception e) {
                return false;
            }
        }
        
        /**
         * 计算两个日期之间的天数差
         * 
         * @param date1 日期1
         * @param date2 日期2
         * @return 天数差（绝对值）
         */
        public static long daysBetween(String date1, String date2) {
            if (date1 == null || date2 == null) {
                return -1;
            }
            
            try {
                LocalDate d1 = LocalDate.parse(date1, DateTimeFormatter.ISO_LOCAL_DATE);
                LocalDate d2 = LocalDate.parse(date2, DateTimeFormatter.ISO_LOCAL_DATE);
                return Math.abs(ChronoUnit.DAYS.between(d1, d2));
            } catch (Exception e) {
                return -1;
            }
        }
        
        /**
         * 正则表达式匹配
         * 
         * @param text 文本
         * @param pattern 正则表达式
         * @return 是否匹配
         */
        public static boolean matches(String text, String pattern) {
            if (text == null || pattern == null) {
                return false;
            }
            
            try {
                return text.matches(pattern);
            } catch (Exception e) {
                return false;
            }
        }
        
        /**
         * 字符串包含检查
         * 
         * @param text 文本
         * @param substring 子字符串
         * @return 是否包含
         */
        public static boolean contains(String text, String substring) {
            if (text == null || substring == null) {
                return false;
            }
            
            return text.contains(substring);
        }
        
        /**
         * 检查列表是否包含所有必需元素
         * 
         * @param actualList 实际列表（可以是 List、数组或逗号分隔的字符串）
         * @param requiredList 必需列表（可以是 List、数组或逗号分隔的字符串）
         * @return 是否包含所有必需元素
         */
        public static boolean listContainsAll(Object actualList, Object requiredList) {
            if (actualList == null || requiredList == null) {
                return false;
            }
            
            try {
                java.util.List<String> actual = convertToList(actualList);
                java.util.List<String> required = convertToList(requiredList);
                
                return actual.containsAll(required);
            } catch (Exception e) {
                return false;
            }
        }
        
        /**
         * 将对象转换为字符串列表
         */
        private static java.util.List<String> convertToList(Object obj) {
            if (obj instanceof java.util.List) {
                @SuppressWarnings("unchecked")
                java.util.List<Object> list = (java.util.List<Object>) obj;
                return list.stream()
                    .map(Object::toString)
                    .collect(java.util.stream.Collectors.toList());
            } else if (obj instanceof Object[]) {
                return java.util.Arrays.stream((Object[]) obj)
                    .map(Object::toString)
                    .collect(java.util.stream.Collectors.toList());
            } else if (obj instanceof String) {
                String str = (String) obj;
                return java.util.Arrays.asList(str.split(","))
                    .stream()
                    .map(String::trim)
                    .collect(java.util.stream.Collectors.toList());
            } else {
                return java.util.Collections.singletonList(obj.toString());
            }
        }
    }
}
