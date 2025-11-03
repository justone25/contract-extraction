// 聊天消息类型
export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  files?: FileInfo[];
  timestamp?: Date;
  toolCalls?: ToolCall[];
  artifacts?: Artifact[];
  thinkingSteps?: string[];  // 思考步骤
  toolCallsChain?: ToolCallInfo[];  // 工具调用链
}

// 文件信息
export interface FileInfo {
  id: string;
  name: string;
  content: string; // Base64 编码
  size?: number;
  type?: string;
  uploadStatus?: 'pending' | 'uploading' | 'success' | 'error'; // 上传状态
  uploadError?: string; // 上传错误信息
  documentId?: string; // 文档ID（上传成功后）
  documentInfo?: DocumentUploadResponse; // 文档上传响应信息
}

// 文档上传响应
export interface DocumentUploadResponse {
  document_id: string;
  business_id: string;
  contract_type: string;
  file_path: string;
  file_hash: string;
  file_size: number;
  status: string; // 'completed' | 'uploaded' | 'failed'
  upload_time: string;
  content_text?: string; // 解析后的Markdown文本内容
  ocr_confidence?: number; // OCR置信度
  error_message?: string; // 错误信息（处理失败时）
}

// 工具调用
export interface ToolCall {
  id: string;
  toolName: string;
  status: 'pending' | 'running' | 'completed' | 'error';
  result?: any;
}

// 工具调用信息（用于工具调用链）
export interface ToolCallInfo {
  tool_name: string;
  input: Record<string, any>;
  output?: any;
  status: 'started' | 'completed' | 'error';
  error?: string;
  timestamp?: number;
}

// Artifact 类型
export interface Artifact {
  id: string;
  type: 'html' | 'json' | 'table' | 'text' | 'image';
  title: string;
  content: any;
  createdAt: Date;
  messageId?: string;
}

export interface HTMLArtifact extends Artifact {
  type: 'html';
  content: string;
  styles?: string;
  scripts?: string;
}

export interface JSONArtifact extends Artifact {
  type: 'json';
  content: Record<string, any>;
}

export interface TableArtifact extends Artifact {
  type: 'table';
  content: {
    headers: string[];
    rows: any[][];
  };
}

// SSE 消息类型
export interface SSEMessage {
  type: 'text' | 'thinking' | 'tool_call_start' | 'tool_call_result' | 'tool_call_end' | 'message_complete' | 'error';
  content?: string;
  tool_name?: string;
  tool_result?: any;
  tool_input?: Record<string, any>;
  thinking_step?: string;  // 单个思考步骤
  thinking_steps?: string[];  // 所有思考步骤
  tool_calls?: ToolCallInfo[];  // 所有工具调用
  message_id: string;
  conversation_id?: string;
  error?: string;
}

