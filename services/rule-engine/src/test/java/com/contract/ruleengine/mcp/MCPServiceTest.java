package com.contract.ruleengine.mcp;

import com.contract.ruleengine.service.RuleExecutionAggregationService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

class MCPServiceTest {

    private MCPService mcpService;
    private RuleExecutionAggregationService aggregationService;
    private ObjectMapper objectMapper;

    @BeforeEach
    void setUp() {
        aggregationService = Mockito.mock(RuleExecutionAggregationService.class);
        objectMapper = new ObjectMapper();
        mcpService = new MCPService(aggregationService, objectMapper);
    }

    @Test
    void testHandleListTools() {
        // 创建请求
        MCPRequest request = new MCPRequest();
        request.setJsonrpc("2.0");
        request.setMethod("tools/list");
        request.setId(1);

        // 处理请求
        MCPResponse response = mcpService.handleRequest(request);

        // 验证响应
        assertNotNull(response);
        assertEquals("2.0", response.getJsonrpc());
        assertEquals(1, response.getId());
        assertNotNull(response.getResult());
        assertNull(response.getError());
    }

    @Test
    void testHandleCallTool() {
        // 创建请求
        MCPRequest request = new MCPRequest();
        request.setJsonrpc("2.0");
        request.setMethod("tools/call");
        request.setId(2);

        Map<String, Object> params = new HashMap<>();
        params.put("name", "test_tool");
        params.put("arguments", new HashMap<>());
        request.setParams(params);

        // 处理请求
        MCPResponse response = mcpService.handleRequest(request);

        // 验证响应
        assertNotNull(response);
        assertEquals("2.0", response.getJsonrpc());
        assertEquals(2, response.getId());
        assertNotNull(response.getResult());
        assertNull(response.getError());
    }

    @Test
    void testInvalidJsonRpcVersion() {
        // 创建无效请求
        MCPRequest request = new MCPRequest();
        request.setJsonrpc("1.0");
        request.setMethod("tools/list");
        request.setId(3);

        // 处理请求
        MCPResponse response = mcpService.handleRequest(request);

        // 验证错误响应
        assertNotNull(response);
        assertNull(response.getResult());
        assertNotNull(response.getError());
        assertEquals(MCPError.INVALID_REQUEST, response.getError().getCode());
    }

    @Test
    void testMethodNotFound() {
        // 创建请求
        MCPRequest request = new MCPRequest();
        request.setJsonrpc("2.0");
        request.setMethod("invalid/method");
        request.setId(4);

        // 处理请求
        MCPResponse response = mcpService.handleRequest(request);

        // 验证错误响应
        assertNotNull(response);
        assertNull(response.getResult());
        assertNotNull(response.getError());
        assertEquals(MCPError.METHOD_NOT_FOUND, response.getError().getCode());
    }

    @Test
    void testMissingToolName() {
        // 创建请求（缺少工具名）
        MCPRequest request = new MCPRequest();
        request.setJsonrpc("2.0");
        request.setMethod("tools/call");
        request.setId(5);
        request.setParams(new HashMap<>());

        // 处理请求
        MCPResponse response = mcpService.handleRequest(request);

        // 验证错误响应
        assertNotNull(response);
        assertNull(response.getResult());
        assertNotNull(response.getError());
        assertEquals(MCPError.INVALID_PARAMS, response.getError().getCode());
    }
}
