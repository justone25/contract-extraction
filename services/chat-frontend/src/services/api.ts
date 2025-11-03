// API 服务
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8006';
const DOCUMENT_INGESTOR_URL = import.meta.env.VITE_DOCUMENT_INGESTOR_URL || 'http://localhost:8001';

export interface ChatRequest {
  message: string;
  files?: FileInfo[];
  conversation_id?: string;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  sse_url: string;
}

export interface FileInfo {
  id: string;
  name: string;
  content: string;
  size?: number;
  type?: string;
}

export interface DocumentUploadResponse {
  document_id: string;
  business_id: string;
  contract_type: string;
  file_path: string;
  file_hash: string;
  file_size: number;
  status: string; // 'completed' | 'uploaded' | 'failed'
  upload_time: string;
  content_text?: string;
  ocr_confidence?: number; // OCR置信度
  error_message?: string; // 错误信息（处理失败时）
}

class ChatAPI {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  async sendMessage(
    message: string,
    files?: FileInfo[],
    conversation_id?: string
  ): Promise<ChatResponse> {
    const response = await fetch(`${this.baseURL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        message,
        files,
        conversation_id,
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return response.json();
  }

  createSSEConnection(
    conversationId: string,
    messageId: string,
    onMessage: (data: any) => void
  ): EventSource {
    const url = `${this.baseURL}/api/chat/stream?conversation_id=${conversationId}&message_id=${messageId}`;
    return new EventSource(url);
  }

  async uploadDocument(
    file: File,
    businessId?: string,  // 改为可选，允许为空
    contractType?: string,
    uploadUser?: string
  ): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    // business_id现在可以为空（如果不提供，document-ingestor会处理为空字符串）
    formData.append('business_id', businessId || '');
    if (contractType) {
      formData.append('contract_type', contractType);
    }
    if (uploadUser) {
      formData.append('upload_user', uploadUser);
    }

    const response = await fetch(`${DOCUMENT_INGESTOR_URL}/api/v1/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`上传失败: ${response.status} ${errorText}`);
    }

    return response.json();
  }
}

export const api = new ChatAPI();

