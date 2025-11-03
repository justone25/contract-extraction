package com.contract.ruleengine.mcp;

import com.contract.ruleengine.dto.RuleExecutionSummary;
import com.contract.ruleengine.dto.RuleTestRequest;
import com.contract.ruleengine.model.Rule;
import com.contract.ruleengine.service.RuleExecutionAggregationService;
import com.contract.ruleengine.service.RuleService;
import com.contract.ruleengine.config.RuleDocumentTypeMapping;
import com.contract.ruleengine.repository.RuleRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.stream.Collectors;

/**
 * MCP 服务
 * 处理 MCP 协议请求，暴露规则引擎工具
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class MCPService {

    private final RuleExecutionAggregationService aggregationService;
    private final RuleService ruleService;
    private final RuleRepository ruleRepository;
    private final ObjectMapper objectMapper;

    /**
     * 处理 MCP 请求
     */
    public MCPResponse handleRequest(MCPRequest request) {
        // 验证请求
        if (request.getJsonrpc() == null || !request.getJsonrpc().equals("2.0")) {
            return MCPResponse.error(
                    request.getId(),
                    MCPError.invalidRequest("Invalid JSON-RPC version"));
        }

        if (request.getMethod() == null || request.getMethod().isEmpty()) {
            return MCPResponse.error(
                    request.getId(),
                    MCPError.invalidRequest("Missing method"));
        }

        // 路由到相应的处理方法
        try {
            return switch (request.getMethod()) {
                case "initialize" -> handleInitialize(request);
                case "tools/list" -> handleListTools(request);
                case "tools/call" -> handleCallTool(request);
                default -> MCPResponse.error(
                        request.getId(),
                        MCPError.methodNotFound(request.getMethod()));
            };
        } catch (Exception e) {
            log.error("Error handling method: " + request.getMethod(), e);
            return MCPResponse.error(
                    request.getId(),
                    MCPError.internalError("Error executing method: " + e.getMessage()));
        }
    }

    /**
     * 处理 initialize 请求
     * Dify 和其他 MCP 客户端在连接时会首先发送此请求
     * 
     * 根据 MCP 规范，initialize 请求参数：
     * - protocolVersion: 客户端支持的协议版本
     * - capabilities: 客户端的能力
     * - clientInfo: 客户端信息（可选）
     * 
     * 响应应包含：
     * - protocolVersion: 服务器支持的协议版本
     * - capabilities: 服务器的能力
     * - serverInfo: 服务器信息
     */
    private MCPResponse handleInitialize(MCPRequest request) {
        log.info("Handling initialize request, params: {}", request.getParams());

        // 提取客户端信息（如果提供）
        Map<String, Object> params = request.getParams();
        String clientProtocolVersion = params != null ? (String) params.getOrDefault("protocolVersion", "2024-11-05")
                : "2024-11-05";

        @SuppressWarnings("unchecked")
        Map<String, Object> clientInfo = params != null ? (Map<String, Object>) params.get("clientInfo") : null;

        if (clientInfo != null) {
            log.info("Client info: name={}, version={}",
                    clientInfo.get("name"),
                    clientInfo.get("version"));
        }

        // 构建响应
        Map<String, Object> result = new HashMap<>();

        // 服务器协议版本（与客户端协商）
        result.put("protocolVersion", clientProtocolVersion);

        // 服务器信息
        Map<String, Object> serverInfo = new HashMap<>();
        serverInfo.put("name", "rule-engine-mcp");
        serverInfo.put("version", "1.0.0");
        result.put("serverInfo", serverInfo);

        // 服务器能力
        Map<String, Object> capabilities = new HashMap<>();

        // 工具能力
        Map<String, Object> toolsCapability = new HashMap<>();
        toolsCapability.put("listChanged", false);
        capabilities.put("tools", toolsCapability);

        result.put("capabilities", capabilities);

        log.info("Initialize response: protocolVersion={}, serverInfo={}",
                result.get("protocolVersion"), serverInfo);

        return MCPResponse.success(request.getId(), result);
    }

    /**
     * 处理 tools/list 请求
     */
    private MCPResponse handleListTools(MCPRequest request) {
        log.info("Handling tools/list request");

        // 定义 rule_engine 暴露的工具列表
        List<Map<String, Object>> tools = new ArrayList<>();

        // 工具1: run_rules - 执行规则比对
        Map<String, Object> runRulesTool = new HashMap<>();
        runRulesTool.put("name", "run_rules");
        runRulesTool.put("description", "执行合同校验规则，对提取的字段进行当前场景的规则比对（R1-R20共20条规则），返回差异报告");

        Map<String, Object> runRulesSchema = new HashMap<>();
        runRulesSchema.put("type", "object");

        Map<String, Object> runRulesProps = new HashMap<>();
        runRulesProps.put("business_id", Map.of(
                "type", "string",
                "description", "业务编号，用于从模拟数据服务（mock-data-services）获取外部系统数据（如信贷系统额度、还款计划、合同登记等），这些数据会与从合同文档中提取的字段进行比对。可用的业务编号包括：BIZ2024001、TEST_DOC_001 等"));
        runRulesProps.put("document_type", Map.of(
                "type", "string",
                "description", "文档类型（可选）"));
        runRulesProps.put("extracted_fields", Map.of(
                "type", "object",
                "description", "提取的字段数据，key为字段名，value为字段值"));
        runRulesProps.put("external_data", Map.of(
                "type", "object",
                "description", "外部系统数据（可选），用于规则比对"));
        runRulesProps.put("rule_set", Map.of(
                "type", "string",
                "description",
                "要执行的规则集合（可选），支持格式：\"R1-R20\"（范围）、\"R1,R2,R3\"（列表）、\"all\"（全部）。不指定则默认执行当前场景的所有规则（R1-R20）"));

        runRulesSchema.put("properties", runRulesProps);
        runRulesSchema.put("required", List.of("business_id", "extracted_fields"));

        runRulesTool.put("inputSchema", runRulesSchema);
        tools.add(runRulesTool);

        // 工具2: get_rule_results - 查询规则执行结果
        Map<String, Object> getRulesTool = new HashMap<>();
        getRulesTool.put("name", "get_rule_results");
        getRulesTool.put("description", "根据批次ID或业务编号查询规则执行结果");

        Map<String, Object> getRulesSchema = new HashMap<>();
        getRulesSchema.put("type", "object");

        Map<String, Object> getRulesProps = new HashMap<>();
        getRulesProps.put("batch_id", Map.of(
                "type", "string",
                "description", "批次ID（与business_id二选一）"));
        getRulesProps.put("business_id", Map.of(
                "type", "string",
                "description", "业务编号（与batch_id二选一）"));

        getRulesSchema.put("properties", getRulesProps);
        getRulesTool.put("inputSchema", getRulesSchema);
        tools.add(getRulesTool);

        // 工具3: list_rules_by_document_type - 根据文档类型列出支持的规则
        Map<String, Object> listRulesTool = new HashMap<>();
        listRulesTool.put("name", "list_rules_by_document_type");
        listRulesTool.put("description", "根据文档类型列出系统支持的规则列表，供用户选择");

        Map<String, Object> listRulesSchema = new HashMap<>();
        listRulesSchema.put("type", "object");

        Map<String, Object> listRulesProps = new HashMap<>();
        listRulesProps.put("document_type", Map.of(
                "type", "string",
                "description", "文档类型（必需），如 loan_contract, guarantee_contract 等",
                "enum", List.of(
                        "loan_contract", "guarantee_contract", "mortgage_contract",
                        "pledge_contract", "financing_contract", "loan_voucher",
                        "withdrawal_application", "resolution", "credit_approval")));
        listRulesProps.put("only_current_scenario", Map.of(
                "type", "boolean",
                "description", "是否只返回当前场景（R1-R20）的规则，默认 true"));

        listRulesSchema.put("properties", listRulesProps);
        listRulesSchema.put("required", List.of("document_type"));
        listRulesTool.put("inputSchema", listRulesSchema);
        tools.add(listRulesTool);

        Map<String, Object> result = new HashMap<>();
        result.put("tools", tools);

        return MCPResponse.success(request.getId(), result);
    }

    /**
     * 处理 tools/call 请求
     */
    private MCPResponse handleCallTool(MCPRequest request) {
        log.info("Handling tools/call request");

        Map<String, Object> params = request.getParams();
        if (params == null || !params.containsKey("name")) {
            return MCPResponse.error(
                    request.getId(),
                    MCPError.invalidParams("Missing tool name"));
        }

        String toolName = (String) params.get("name");
        @SuppressWarnings("unchecked")
        Map<String, Object> arguments = (Map<String, Object>) params.getOrDefault("arguments", new HashMap<>());

        log.info("Calling tool: {} with arguments: {}", toolName, arguments);

        try {
            return switch (toolName) {
                case "run_rules" -> handleRunRules(request.getId(), arguments);
                case "get_rule_results" -> handleGetRuleResults(request.getId(), arguments);
                case "list_rules_by_document_type" -> handleListRulesByDocumentType(request.getId(), arguments);
                default -> MCPResponse.error(
                        request.getId(),
                        MCPError.methodNotFound("Unknown tool: " + toolName));
            };
        } catch (Exception e) {
            log.error("Error executing tool: " + toolName, e);
            return MCPResponse.error(
                    request.getId(),
                    MCPError.internalError("Tool execution failed: " + e.getMessage()));
        }
    }

    /**
     * 处理 run_rules 工具调用
     */
    private MCPResponse handleRunRules(Object requestId, Map<String, Object> arguments) {
        try {
            // 验证必需参数
            String businessId = (String) arguments.get("business_id");
            if (businessId == null || businessId.isEmpty()) {
                return MCPResponse.error(requestId,
                        MCPError.invalidParams("Missing required parameter: business_id"));
            }

            @SuppressWarnings("unchecked")
            Map<String, Object> extractedFieldsRaw = (Map<String, Object>) arguments.get("extracted_fields");
            if (extractedFieldsRaw == null) {
                return MCPResponse.error(requestId,
                        MCPError.invalidParams("Missing required parameter: extracted_fields"));
            }

            Map<String, Object> extractedFields = extractedFieldsRaw.entrySet().stream()
                    .filter(entry -> {
                        Object value = entry.getValue();
                        if (value == null) {
                            return false;
                        }
                        if (value instanceof String str) {
                            return !str.trim().isEmpty();
                        }
                        if (value instanceof Map<?, ?> map) {
                            return !map.isEmpty();
                        }
                        if (value instanceof Collection<?> collection) {
                            return !collection.isEmpty();
                        }
                        return true;
                    })
                    .collect(Collectors.toMap(Map.Entry::getKey, Map.Entry::getValue));

            if (extractedFields.isEmpty()) {
                log.warn("run_rules aborted: no high-confidence extracted fields provided for business {}", businessId);
                return MCPResponse.error(requestId,
                        MCPError.invalidParams("No extracted_fields provided or all fields are empty/low-confidence"));
            }

            // 获取 rule_set 参数（可选）
            String ruleSet = (String) arguments.get("rule_set");
            boolean onlyCurrentScenario = true; // 默认只执行当前场景（R1-R20）

            // 构建规则测试请求
            RuleTestRequest testRequest = new RuleTestRequest();
            testRequest.setBusinessId(businessId);
            testRequest.setDocumentType((String) arguments.get("document_type"));
            testRequest.setExtractedFields(extractedFields);
            @SuppressWarnings("unchecked")
            Map<String, Object> externalData = (Map<String, Object>) arguments.get("external_data");
            testRequest.setExternalData(externalData);

            // 执行规则
            log.info("Executing rules for business_id: {}, rule_set: {}", businessId, ruleSet);
            RuleExecutionSummary summary = aggregationService.executeRulesBySet(
                    testRequest, ruleSet, onlyCurrentScenario);

            // 转换为 MCP 响应格式
            Map<String, Object> resultContent = new HashMap<>();
            resultContent.put("batch_id", summary.getBatchId());
            resultContent.put("business_id", summary.getBusinessId());
            resultContent.put("total_rules", summary.getTotalRules());
            resultContent.put("passed_rules", summary.getPassedRules());
            resultContent.put("warning_rules", summary.getWarningRules());
            resultContent.put("error_rules", summary.getErrorRules());
            resultContent.put("start_time", summary.getStartTime());
            resultContent.put("end_time", summary.getEndTime());
            resultContent.put("duration_ms", summary.getDurationMs());
            resultContent.put("execution_status", summary.getExecutionStatus());
            resultContent.put("results", summary.getResults());

            Map<String, Object> result = new HashMap<>();
            result.put("content", List.of(
                    Map.of(
                            "type", "text",
                            "text", objectMapper.writeValueAsString(resultContent))));

            return MCPResponse.success(requestId, result);

        } catch (Exception e) {
            log.error("Error in run_rules", e);
            return MCPResponse.error(requestId,
                    MCPError.internalError("Failed to execute rules: " + e.getMessage()));
        }
    }

    /**
     * 处理 get_rule_results 工具调用
     */
    private MCPResponse handleGetRuleResults(Object requestId, Map<String, Object> arguments) {
        try {
            String batchId = (String) arguments.get("batch_id");
            String businessId = (String) arguments.get("business_id");

            if (batchId == null && businessId == null) {
                return MCPResponse.error(requestId,
                        MCPError.invalidParams("Must provide either batch_id or business_id"));
            }

            RuleExecutionSummary summary;
            if (batchId != null) {
                log.info("Getting execution summary for batch_id: {}", batchId);
                summary = aggregationService.getExecutionSummary(batchId);
            } else {
                log.info("Getting execution history for business_id: {}", businessId);
                List<RuleExecutionSummary> history = aggregationService.getExecutionHistory(businessId);
                if (history.isEmpty()) {
                    return MCPResponse.error(requestId,
                            MCPError.internalError("No execution found for business_id: " + businessId));
                }
                summary = history.get(0); // 返回最新的一次执行
            }

            // 转换为 MCP 响应格式
            Map<String, Object> resultContent = new HashMap<>();
            resultContent.put("batch_id", summary.getBatchId());
            resultContent.put("business_id", summary.getBusinessId());
            resultContent.put("total_rules", summary.getTotalRules());
            resultContent.put("passed_rules", summary.getPassedRules());
            resultContent.put("warning_rules", summary.getWarningRules());
            resultContent.put("error_rules", summary.getErrorRules());
            resultContent.put("start_time", summary.getStartTime());
            resultContent.put("end_time", summary.getEndTime());
            resultContent.put("duration_ms", summary.getDurationMs());
            resultContent.put("execution_status", summary.getExecutionStatus());
            resultContent.put("results", summary.getResults());

            Map<String, Object> result = new HashMap<>();
            result.put("content", List.of(
                    Map.of(
                            "type", "text",
                            "text", objectMapper.writeValueAsString(resultContent))));

            return MCPResponse.success(requestId, result);

        } catch (Exception e) {
            log.error("Error in get_rule_results", e);
            return MCPResponse.error(requestId,
                    MCPError.internalError("Failed to get rule results: " + e.getMessage()));
        }
    }

    /**
     * 处理 list_rules_by_document_type 工具调用
     */
    private MCPResponse handleListRulesByDocumentType(Object requestId, Map<String, Object> arguments) {
        try {
            String documentType = (String) arguments.get("document_type");
            if (documentType == null || documentType.isEmpty()) {
                return MCPResponse.error(requestId,
                        MCPError.invalidParams("Missing required parameter: document_type"));
            }

            // 检查文档类型是否受支持
            if (!RuleDocumentTypeMapping.isSupportedDocumentType(documentType)) {
                return MCPResponse.error(requestId,
                        MCPError.invalidParams("Unsupported document type: " + documentType));
            }

            // 获取 only_current_scenario 参数（默认 true）
            Boolean onlyCurrentScenario = (Boolean) arguments.getOrDefault("only_current_scenario", true);

            // 获取该文档类型支持的规则
            List<Rule> rules = ruleService.getRulesByDocumentType(documentType, onlyCurrentScenario);

            // 构建响应
            List<Map<String, Object>> ruleList = new ArrayList<>();
            for (Rule rule : rules) {
                Map<String, Object> ruleInfo = new HashMap<>();
                ruleInfo.put("rule_id", rule.getRuleId());
                ruleInfo.put("rule_code", getRuleCode(rule.getRuleId()));
                ruleInfo.put("rule_name", rule.getName());
                ruleInfo.put("description", rule.getDescription());
                ruleInfo.put("severity", rule.getSeverity());
                ruleInfo.put("priority", rule.getPriority());
                ruleInfo.put("enabled", rule.isEnabled());
                ruleList.add(ruleInfo);
            }

            Map<String, Object> resultContent = new HashMap<>();
            resultContent.put("document_type", documentType);
            resultContent.put("only_current_scenario", onlyCurrentScenario);
            resultContent.put("total_rules", rules.size());
            resultContent.put("rules", ruleList);

            Map<String, Object> result = new HashMap<>();
            result.put("content", List.of(
                    Map.of(
                            "type", "text",
                            "text", objectMapper.writeValueAsString(resultContent))));

            return MCPResponse.success(requestId, result);

        } catch (Exception e) {
            log.error("Error in list_rules_by_document_type", e);
            return MCPResponse.error(requestId,
                    MCPError.internalError("Failed to list rules: " + e.getMessage()));
        }
    }

    /**
     * 获取规则的 rule_code（通过 rule_id 查询数据库）
     */
    private String getRuleCode(String ruleId) {
        return ruleRepository.findByRuleId(ruleId)
                .map(entity -> entity.getRuleCode())
                .orElse(null);
    }
}
