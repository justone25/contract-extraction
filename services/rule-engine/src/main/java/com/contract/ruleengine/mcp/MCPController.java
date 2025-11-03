package com.contract.ruleengine.mcp;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * MCP 协议控制器
 * 支持 JSON-RPC 2.0 over HTTP POST 和 SSE
 */
@Slf4j
@RestController
@RequestMapping("/mcp")
@RequiredArgsConstructor
public class MCPController {

    private final MCPService mcpService;

    // SSE 连接管理
    private final Map<String, SseEmitter> emitters = new ConcurrentHashMap<>();
    private final ScheduledExecutorService heartbeatScheduler = Executors.newScheduledThreadPool(1);

    /**
     * 处理 MCP 请求（HTTP POST）
     */
    @PostMapping
    public ResponseEntity<?> handleRequest(@RequestBody MCPRequest request) {
        log.info("Received MCP request: method={}, id={}", request.getMethod(), request.getId());

        try {
            // 检查是否是通知（没有 id 字段）
            if (request.getId() == null) {
                // 这是一个通知，不需要响应
                log.info("Received notification: method={}", request.getMethod());

                // 处理通知（静默处理，不返回响应）
                if ("notifications/initialized".equals(request.getMethod())) {
                    log.info("Client initialized notification received");
                    // 对于通知，返回 204 No Content
                    return ResponseEntity.noContent().build();
                }

                // 其他通知也静默处理
                return ResponseEntity.noContent().build();
            }

            // 这是请求，需要响应
            MCPResponse response = mcpService.handleRequest(request);
            return ResponseEntity.ok(response);

        } catch (Exception e) {
            log.error("Error handling MCP request", e);

            // 如果是通知，错误也不返回响应
            if (request.getId() == null) {
                return ResponseEntity.noContent().build();
            }

            MCPResponse errorResponse = MCPResponse.error(
                    request.getId(),
                    MCPError.internalError("Internal server error: " + e.getMessage()));
            return ResponseEntity.ok(errorResponse);
        }
    }

    /**
     * SSE 端点 - 用于 Dify 等工具的 MCP 集成
     */
    @GetMapping(path = "/sse", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter handleSSE(@RequestParam(required = false) String clientId) {
        // 生成客户端 ID
        String id = clientId != null ? clientId : "client-" + System.currentTimeMillis();

        // 创建 SSE Emitter（30分钟超时）
        SseEmitter emitter = new SseEmitter(30 * 60 * 1000L);
        emitters.put(id, emitter);

        log.info("SSE connection established: clientId={}", id);

        // 连接完成或超时时清理
        emitter.onCompletion(() -> {
            log.info("SSE connection completed: clientId={}", id);
            emitters.remove(id);
        });

        emitter.onTimeout(() -> {
            log.info("SSE connection timeout: clientId={}", id);
            emitters.remove(id);
        });

        emitter.onError((ex) -> {
            log.error("SSE connection error: clientId={}", id, ex);
            emitters.remove(id);
        });

        try {
            // 发送初始连接确认消息
            SseEmitter.SseEventBuilder event = SseEmitter.event()
                    .name("connected")
                    .data(Map.of(
                            "clientId", id,
                            "message", "MCP SSE connection established",
                            "timestamp", System.currentTimeMillis()));
            emitter.send(event);

            // 启动心跳（每30秒）
            startHeartbeat(id, emitter);

        } catch (IOException e) {
            log.error("Error sending initial SSE message", e);
            emitters.remove(id);
            emitter.completeWithError(e);
        }

        return emitter;
    }

    /**
     * 通过 SSE 接收 MCP 请求（POST 到 /sse/request）
     */
    @PostMapping("/sse/request")
    public ResponseEntity<Map<String, Object>> handleSseRequest(
            @RequestBody MCPRequest request,
            @RequestParam String clientId) {

        log.info("Received SSE MCP request: clientId={}, method={}, id={}",
                clientId, request.getMethod(), request.getId());

        SseEmitter emitter = emitters.get(clientId);
        if (emitter == null) {
            log.warn("SSE emitter not found: clientId={}", clientId);
            return ResponseEntity.badRequest()
                    .body(Map.of("error", "SSE connection not found"));
        }

        try {
            // 处理 MCP 请求
            MCPResponse response = mcpService.handleRequest(request);

            // 通过 SSE 发送响应
            SseEmitter.SseEventBuilder event = SseEmitter.event()
                    .name("mcp-response")
                    .id(String.valueOf(response.getId()))
                    .data(response);
            emitter.send(event);

            return ResponseEntity.ok(Map.of(
                    "status", "sent",
                    "messageId", response.getId()));

        } catch (Exception e) {
            log.error("Error handling SSE MCP request", e);
            return ResponseEntity.internalServerError()
                    .body(Map.of("error", e.getMessage()));
        }
    }

    /**
     * 启动心跳机制
     */
    private void startHeartbeat(String clientId, SseEmitter emitter) {
        heartbeatScheduler.scheduleAtFixedRate(() -> {
            if (!emitters.containsKey(clientId)) {
                return; // 连接已关闭
            }

            try {
                SseEmitter.SseEventBuilder event = SseEmitter.event()
                        .name("heartbeat")
                        .data(Map.of(
                                "timestamp", System.currentTimeMillis(),
                                "clientId", clientId));
                emitter.send(event);
                log.debug("Sent heartbeat to clientId={}", clientId);
            } catch (IOException e) {
                log.error("Error sending heartbeat: clientId={}", clientId, e);
                emitters.remove(clientId);
                emitter.completeWithError(e);
            }
        }, 30, 30, TimeUnit.SECONDS);
    }

    /**
     * 健康检查
     */
    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> health() {
        return ResponseEntity.ok(Map.of(
                "status", "UP",
                "activeConnections", emitters.size(),
                "timestamp", System.currentTimeMillis()));
    }
}
