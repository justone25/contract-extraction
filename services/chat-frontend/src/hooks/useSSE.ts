// SSE Hook
import { useEffect, useRef, useState } from 'react';
import { SSEMessage } from '@/types/chat';

export function useSSE(url: string | null, onMessage: (data: SSEMessage) => void) {
  const [status, setStatus] = useState<'connected' | 'disconnected' | 'connecting'>('disconnected');
  const [error, setError] = useState<string | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const onMessageRef = useRef(onMessage);
  
  // 保持 onMessage 引用最新
  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    if (!url) {
      setStatus('disconnected');
      return;
    }

    // 如果已经有连接，先关闭
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    const connect = () => {
      setStatus('connecting');
      const eventSource = new EventSource(url);

      eventSource.onopen = () => {
        setStatus('connected');
        setError(null);
      };

      eventSource.onmessage = (event) => {
        try {
          // EventSource API 会自动处理 "data: " 前缀，event.data 应该是纯 JSON
          // 但如果后端发送格式有问题，我们需要处理
          let dataStr = event.data;
          
          // 如果包含 "data: " 前缀，去掉它
          if (dataStr.startsWith('data: ')) {
            dataStr = dataStr.substring(6);
          }
          
          // 去掉可能的换行符
          dataStr = dataStr.trim();
          
          const data = JSON.parse(dataStr) as SSEMessage;
          onMessageRef.current(data);
        } catch (e) {
          console.error('Failed to parse SSE message:', e);
          console.error('Raw event data:', event.data);
          setError(`Parse error: ${e instanceof Error ? e.message : 'Unknown error'}`);
        }
      };

      eventSource.onerror = (e) => {
        console.log('SSE error event:', e);
        // 检查连接状态
        if (eventSource.readyState === EventSource.CLOSED) {
          console.log('SSE connection closed');
          setStatus('disconnected');
          // 连接已关闭，可能是正常的流结束
          // 不设置错误，让前端知道流已结束
        } else {
          setStatus('disconnected');
          setError('Connection error');
        }
        // 关闭连接
        eventSource.close();
      };

      eventSourceRef.current = eventSource;
    };

    connect();

    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
      setStatus('disconnected');
    };
  }, [url]); // 移除 onMessage 依赖，避免重复创建连接

  const disconnect = () => {
    eventSourceRef.current?.close();
    setStatus('disconnected');
  };

  return { status, error, disconnect };
}

