import React, { useEffect, useRef, useState } from 'react';
import { Message } from '@/types/chat';
import { ChatMessage } from './ChatMessage';

interface MessageListProps {
  messages: Message[];
  isStreaming?: boolean;
}

export const MessageList: React.FC<MessageListProps> = ({ messages, isStreaming }) => {
  const listRef = useRef<HTMLDivElement>(null);
  const [isAtBottom, setIsAtBottom] = useState(true);

  // 自动滚动到底部
  useEffect(() => {
    if (listRef.current && isAtBottom) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, isAtBottom]);

  const handleScroll = () => {
    if (listRef.current) {
      const { scrollTop, scrollHeight, clientHeight } = listRef.current;
      setIsAtBottom(scrollHeight - scrollTop - clientHeight < 100);
    }
  };

  const scrollToBottom = () => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
      setIsAtBottom(true);
    }
  };

  return (
    <div className="message-list flex-1 overflow-y-auto" ref={listRef} onScroll={handleScroll}>
      {messages.length === 0 ? (
        <div className="welcome-message py-16 text-center text-gray-500">
          <h2 className="text-2xl font-bold mb-4">欢迎使用合同校验助手</h2>
          <p>我可以帮助您上传合同文档、提取关键字段、执行规则校验并生成报告。</p>
        </div>
      ) : (
        <div className="messages-container space-y-4 py-4">
          {messages.map(message => (
            <ChatMessage key={message.id} message={message} />
          ))}
          {isStreaming && (
            <div className="streaming-indicator p-4 text-gray-500 text-sm">
              正在思考...
            </div>
          )}
        </div>
      )}
      {!isAtBottom && (
        <button
          className="scroll-to-bottom fixed bottom-28 right-8 p-2 bg-accent text-white rounded-full shadow-lg hover:bg-accent-hover z-20"
          onClick={scrollToBottom}
        >
          ↓
        </button>
      )}
    </div>
  );
};

