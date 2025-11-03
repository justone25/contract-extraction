package com.contract.ruleengine.mcp;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

/**
 * MCP 错误
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonInclude(JsonInclude.Include.NON_NULL)
public class MCPError {
    
    @JsonProperty("code")
    private Integer code;
    
    @JsonProperty("message")
    private String message;
    
    @JsonProperty("data")
    private Object data;
    
    // 标准错误码
    public static final int PARSE_ERROR = -32700;
    public static final int INVALID_REQUEST = -32600;
    public static final int METHOD_NOT_FOUND = -32601;
    public static final int INVALID_PARAMS = -32602;
    public static final int INTERNAL_ERROR = -32603;
    
    /**
     * 创建解析错误
     */
    public static MCPError parseError(String message) {
        return MCPError.builder()
                .code(PARSE_ERROR)
                .message(message)
                .build();
    }
    
    /**
     * 创建无效请求错误
     */
    public static MCPError invalidRequest(String message) {
        return MCPError.builder()
                .code(INVALID_REQUEST)
                .message(message)
                .build();
    }
    
    /**
     * 创建方法未找到错误
     */
    public static MCPError methodNotFound(String method) {
        return MCPError.builder()
                .code(METHOD_NOT_FOUND)
                .message("Method not found: " + method)
                .build();
    }
    
    /**
     * 创建无效参数错误
     */
    public static MCPError invalidParams(String message) {
        return MCPError.builder()
                .code(INVALID_PARAMS)
                .message(message)
                .build();
    }
    
    /**
     * 创建内部错误
     */
    public static MCPError internalError(String message) {
        return MCPError.builder()
                .code(INTERNAL_ERROR)
                .message(message)
                .build();
    }
}
