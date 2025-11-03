// 聊天 Hook
import { useState, useCallback } from 'react';
import { Message, FileInfo } from '@/types/chat';
import { api } from '@/services/api';
import { useSSE } from './useSSE';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8006';

const CONVERSATION_ID_STORAGE_KEY = 'chat_current_conversation_id';

// 从localStorage加载conversation_id
function loadConversationId(): string | null {
  try {
    return localStorage.getItem(CONVERSATION_ID_STORAGE_KEY);
  } catch {
    return null;
  }
}

// 保存conversation_id到localStorage
function saveConversationId(conversationId: string | null) {
  try {
    if (conversationId) {
      localStorage.setItem(CONVERSATION_ID_STORAGE_KEY, conversationId);
    } else {
      localStorage.removeItem(CONVERSATION_ID_STORAGE_KEY);
    }
  } catch (error) {
    console.error('Failed to save conversation_id:', error);
  }
}

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [files, setFiles] = useState<FileInfo[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [currentConversationId, setCurrentConversationIdState] = useState<string | null>(loadConversationId());
  const [sseUrl, setSseUrl] = useState<string | null>(null);
  
  // 包装setCurrentConversationId，同时保存到localStorage
  const setCurrentConversationId = useCallback((id: string | null) => {
    setCurrentConversationIdState(id);
    saveConversationId(id);
  }, []);

  // SSE 消息处理
  const handleSSEMessage = useCallback((data: any) => {
    console.log('Received SSE message:', data.type, data);
    
    if (data.type === 'text') {
      // 更新最后一条消息
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant') {
          return [
            ...prev.slice(0, -1),
            { ...lastMsg, content: (lastMsg.content || '') + (data.content || '') }
          ];
        }
        return prev;
      });
    } else if (data.type === 'thinking') {
      // 添加思考步骤
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant') {
          const thinkingSteps = lastMsg.thinkingSteps || [];
          return [
            ...prev.slice(0, -1),
            { ...lastMsg, thinkingSteps: [...thinkingSteps, data.thinking_step || ''] }
          ];
        }
        return prev;
      });
    } else if (data.type === 'tool_call_start') {
      // 工具调用开始
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant') {
          const toolCallsChain = lastMsg.toolCallsChain || [];
          toolCallsChain.push({
            tool_name: data.tool_name || 'unknown',
            input: data.tool_input || {},
            status: 'started',
            timestamp: Date.now()
          });
          return [
            ...prev.slice(0, -1),
            { ...lastMsg, toolCallsChain }
          ];
        }
        return prev;
      });
    } else if (data.type === 'tool_call_result') {
      // 工具调用结果
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant') {
          const toolCallsChain = lastMsg.toolCallsChain || [];
          if (toolCallsChain.length > 0) {
            const lastCall = toolCallsChain[toolCallsChain.length - 1];
            lastCall.status = 'completed';
            lastCall.output = data.tool_result;
          }
          return [
            ...prev.slice(0, -1),
            { ...lastMsg, toolCallsChain: [...toolCallsChain] }
          ];
        }
        return prev;
      });
    } else if (data.type === 'message_complete') {
      // 确保消息内容完整（使用 message_complete 中的完整内容）
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant') {
          // 如果 message_complete 提供了完整内容，使用它（确保完整性）
          const finalContent = data.content || lastMsg.content || '';
          return [
            ...prev.slice(0, -1),
            { 
              ...lastMsg, 
              content: finalContent,
              thinkingSteps: data.thinking_steps || lastMsg.thinkingSteps,
              toolCallsChain: data.tool_calls || lastMsg.toolCallsChain
            }
          ];
        }
        return prev;
      });
      setIsStreaming(false);
      setIsSending(false);
      console.log('Message complete, streaming stopped');
    } else if (data.type === 'tool_call_end') {
      // 工具调用结束，但可能还在等待结果
      // 不立即设置 isStreaming=false，等待 message_complete
    } else if (data.type === 'error') {
      setIsStreaming(false);
      setIsSending(false);
      // 添加错误消息
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant' && !lastMsg.content) {
          // 如果最后一条消息是空的助手消息，更新它
          return [
            ...prev.slice(0, -1),
            { ...lastMsg, content: `错误: ${data.error}` }
          ];
        } else {
          // 否则添加新的错误消息
          return [...prev, {
            id: Date.now().toString(),
            role: 'assistant',
            content: `错误: ${data.error}`,
            timestamp: new Date()
          }];
        }
      });
    }
  }, []);

  // 构建完整的 SSE URL（如果后端返回的是相对路径）
  const fullSseUrl = sseUrl 
    ? (sseUrl.startsWith('http') ? sseUrl : `${API_BASE_URL}${sseUrl}`)
    : null;

  // 使用 SSE Hook
  useSSE(fullSseUrl, handleSSEMessage);

  // 发送消息
  const sendMessage = useCallback(async (content?: string, messageFiles?: FileInfo[]) => {
    const messageContent = content || input;
    const filesToSend = messageFiles || files;
    
    // 只发送成功上传的文件
    const messageFilesToSend = filesToSend.filter(f => f.uploadStatus === 'success');

    if (!messageContent.trim() && messageFilesToSend.length === 0) {
      return;
    }

    setIsSending(true);
    setIsStreaming(true);

    // 添加用户消息
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: messageContent,
      files: messageFilesToSend,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);

    try {
      // 发送到后端，传递当前会话ID以保持会话连续性
      const response = await api.sendMessage(messageContent, messageFilesToSend, currentConversationId || undefined);
      
      setCurrentConversationId(response.conversation_id);
      setSseUrl(response.sse_url);

      // 添加占位的 AI 消息
      const aiMessage: Message = {
        id: response.message_id,
        role: 'assistant',
        content: '',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, aiMessage]);

      // 清空输入
      setInput('');
      setFiles([]);
    } catch (error) {
      console.error('Failed to send message:', error);
      setIsSending(false);
      setIsStreaming(false);
      // 添加错误消息
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'assistant',
        content: `发送失败: ${error instanceof Error ? error.message : 'Unknown error'}`,
        timestamp: new Date()
      }]);
    }
  }, [input, files, currentConversationId]);

  // 添加文件（直接上传到 document-ingestor）
  const addFile = useCallback(async (file: File) => {
    const fileId = Date.now().toString();
    
    // 创建初始文件信息，状态为 uploading
    const fileInfo: FileInfo = {
      id: fileId,
      name: file.name,
      content: '', // 不再需要 Base64 内容
      size: file.size,
      type: file.type,
      uploadStatus: 'uploading'
    };
    
    // 立即添加到文件列表，显示上传状态
    setFiles(prev => [...prev, fileInfo]);
    
    try {
      // 从用户消息中提取业务编号（如果用户在上传文件时提供了）
      // 业务编号格式：BIZ2024**** 或类似格式
      // 如果用户没有提供，则使用空字符串（document-ingestor会处理空值）
      let businessId = '';
      
      // 尝试从input中提取业务编号
      if (input) {
        const bizMatch = input.match(/(BIZ\d+|业务编号[：:]\s*([A-Z0-9_]+))/i);
        if (bizMatch) {
          businessId = bizMatch[2] || bizMatch[1];
          console.log(`[文件上传] 从用户输入中提取业务编号: ${businessId}`);
        }
      }
      
      // 如果没有找到业务编号，保持为空
      // document-ingestor现在支持空的business_id
      
      // 上传到 document-ingestor（business_id可以为空）
      const uploadResponse = await api.uploadDocument(
        file,
        businessId || '', // 允许为空
        undefined, // contract_type 可选
        'chat_user' // upload_user
      );
      
      // 根据响应中的status字段确定上传状态
      let uploadStatus: 'success' | 'error' = 'success';
      let uploadError: string | undefined = undefined;
      
      if (uploadResponse.status === 'failed') {
        // OCR处理失败
        uploadStatus = 'error';
        uploadError = uploadResponse.error_message || 'OCR处理失败';
      } else if (uploadResponse.status === 'uploaded') {
        // 已上传但未处理完成（可能是非图片文件）
        uploadStatus = 'success'; // 对于非图片文件，uploaded也算成功
      } else if (uploadResponse.status === 'completed') {
        // 处理完成
        uploadStatus = 'success';
      }
      
      // 更新文件信息
      const fileInfoWithStatus: FileInfo = {
        ...fileInfo,
        uploadStatus,
        uploadError,
        documentId: uploadResponse.document_id,
        documentInfo: uploadResponse
      };
      
      setFiles(prev => prev.map(f => f.id === fileId ? fileInfoWithStatus : f));
      
      return fileInfoWithStatus;
    } catch (error) {
      // 更新文件信息为失败状态
      const errorFileInfo: FileInfo = {
        ...fileInfo,
        uploadStatus: 'error',
        uploadError: error instanceof Error ? error.message : '上传失败'
      };
      
      setFiles(prev => prev.map(f => f.id === fileId ? errorFileInfo : f));
      
      throw error;
    }
  }, [currentConversationId]);

  // 移除文件
  const removeFile = useCallback((fileId: string) => {
    setFiles(prev => prev.filter(f => f.id !== fileId));
  }, []);

  return {
    messages,
    input,
    setInput,
    files,
    sendMessage,
    addFile,
    removeFile,
    isStreaming,
    isSending,
    currentConversationId
  };
}
