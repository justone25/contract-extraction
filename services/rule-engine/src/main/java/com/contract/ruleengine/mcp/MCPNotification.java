package com.contract.ruleengine.mcp;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.Map;

/**
 * MCP 通知消息
 * 通知消息没有 id 字段（JSON-RPC 2.0 规范）
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class MCPNotification {

    @JsonProperty("jsonrpc")
    private String jsonrpc = "2.0";

    @JsonProperty("method")
    private String method;

    @JsonProperty("params")
    private Map<String, Object> params;

    /**
     * 创建 initialized 通知
     */
    public static MCPNotification initialized() {
        return MCPNotification.builder()
                .jsonrpc("2.0")
                .method("notifications/initialized")
                .params(Map.of())
                .build();
    }
}
