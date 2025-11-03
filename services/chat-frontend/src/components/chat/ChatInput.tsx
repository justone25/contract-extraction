import React, { useState, useRef, useEffect } from 'react';
import { FileInfo } from '@/types/chat';
import { FilePreviewCard } from './FilePreviewCard';

interface ChatInputProps {
  input: string;
  setInput: (value: string) => void;
  files: FileInfo[];
  onSend: () => void;
  onAddFile: (file: File) => void;
  onRemoveFile: (fileId: string) => void;
  disabled?: boolean;
}

export const ChatInput: React.FC<ChatInputProps> = ({
  input,
  setInput,
  files,
  onSend,
  onAddFile,
  onRemoveFile,
  disabled = false
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // 自动调整高度
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  }, [input]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!disabled && (input.trim() || files.length > 0)) {
        onSend();
      }
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      onAddFile(file);
    }
    // 重置 input，允许重复选择同一文件
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleFileClick = () => {
    fileInputRef.current?.click();
  };

  const canSend = !disabled && (input.trim() || files.length > 0);

  return (
    <div className="chat-input-container">
      {/* 文件预览 */}
      {files.length > 0 && (
        <div className="file-preview-list mb-2 flex flex-wrap gap-2">
          {files.map(file => (
            <FilePreviewCard
              key={file.id}
              file={file}
              onRemove={onRemoveFile}
            />
          ))}
        </div>
      )}

      {/* 输入区域 - ChatGPT 风格 */}
      <div className="input-wrapper flex items-center gap-2 bg-white rounded-2xl border border-gray-200/50 px-3 py-3">
        <button
          className="file-upload-btn p-1.5 hover:bg-gray-100 rounded-lg transition-colors flex-shrink-0"
          onClick={handleFileClick}
          disabled={disabled}
          title="上传文件"
        >
          <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
        </button>
        <input
          ref={fileInputRef}
          type="file"
          className="hidden"
          accept=".pdf,.doc,.docx,.png,.jpg,.jpeg"
          onChange={handleFileSelect}
        />
          <textarea
            ref={textareaRef}
            className="chat-input flex-1 bg-transparent resize-none focus:outline-none text-base leading-6 max-h-[200px] overflow-y-auto py-1"
            placeholder="询问任何问题..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
            disabled={disabled}
          />
        {canSend ? (
          <button
            className="send-btn p-1.5 bg-black text-white rounded-lg hover:bg-gray-800 transition-colors flex-shrink-0 disabled:opacity-50 disabled:cursor-not-allowed"
            onClick={onSend}
            disabled={!canSend}
            title="发送"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          </button>
        ) : (
          <button
            className="send-btn p-1.5 text-gray-400 hover:text-gray-600 transition-colors flex-shrink-0"
            disabled
            title="发送"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          </button>
        )}
      </div>
    </div>
  );
};

