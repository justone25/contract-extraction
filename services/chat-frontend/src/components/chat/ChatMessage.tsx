import React from 'react';
import { Message } from '@/types/chat';
import ReactMarkdown from 'react-markdown';
import { ThinkingChain } from './ThinkingChain';

interface ChatMessageProps {
  message: Message;
}

export const ChatMessage: React.FC<ChatMessageProps> = ({ message }) => {
  const isUser = message.role === 'user';
  
  return (
    <div className={`message flex gap-4 py-4 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="avatar w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-gray-200">
          🤖
        </div>
      )}
      <div className={`content flex-1 ${isUser ? 'flex justify-end' : ''}`}>
        <div className={`message-bubble max-w-[85%] ${isUser ? 'bg-blue-500 text-white rounded-2xl rounded-tr-sm px-4 py-2' : 'bg-gray-100 text-gray-800 rounded-2xl rounded-tl-sm px-4 py-2'}`}>
          {isUser ? (
            <div className="whitespace-pre-wrap text-sm">{message.content}</div>
          ) : (
            <>
              <div className="prose prose-sm max-w-none text-sm">
                <ReactMarkdown>{message.content || '正在思考...'}</ReactMarkdown>
              </div>
              {/* 显示思考和工具调用链（仅在消息完成后显示） */}
              {message.content && <ThinkingChain message={message} />}
            </>
          )}
          {message.files && message.files.length > 0 && (
            <div className="files mt-2 flex flex-wrap gap-2">
              {message.files.map(file => (
                <div key={file.id} className={`file-badge px-2 py-1 rounded text-xs ${isUser ? 'bg-blue-600 text-white' : 'bg-gray-200 text-gray-700'}`}>
                  📎 {file.name}
                </div>
              ))}
            </div>
          )}
          {message.timestamp && (
            <div className={`timestamp text-xs mt-1 ${isUser ? 'text-blue-100' : 'text-gray-500'}`}>
              {new Date(message.timestamp).toLocaleTimeString()}
            </div>
          )}
        </div>
      </div>
      {isUser && (
        <div className="avatar w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-blue-500 text-white">
          👤
        </div>
      )}
    </div>
  );
};

