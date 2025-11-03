package com.contract.ruleengine.mcp;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

/**
 * MCP 响应
 * JSON-RPC 2.0 格式
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonInclude(JsonInclude.Include.NON_NULL)
public class MCPResponse {
    
    @JsonProperty("jsonrpc")
    private String jsonrpc = "2.0";
    
    @JsonProperty("id")
    private Object id;
    
    @JsonProperty("result")
    private Object result;
    
    @JsonProperty("error")
    private MCPError error;
    
    /**
     * 创建成功响应
     */
    public static MCPResponse success(Object id, Object result) {
        return MCPResponse.builder()
                .jsonrpc("2.0")
                .id(id)
                .result(result)
                .build();
    }
    
    /**
     * 创建错误响应
     */
    public static MCPResponse error(Object id, MCPError error) {
        return MCPResponse.builder()
                .jsonrpc("2.0")
                .id(id)
                .error(error)
                .build();
    }
}
