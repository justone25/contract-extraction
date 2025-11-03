import React, { useState, useEffect } from 'react';
import { Sidebar } from './Sidebar';
import { ArtifactsPanel } from './ArtifactsPanel';
import { MessageList } from '../chat/MessageList';
import { ChatInput } from '../chat/ChatInput';
import { useChat } from '@/hooks/useChat';
import { useConversations } from '@/hooks/useConversations';
import { useArtifacts } from '@/hooks/useArtifacts';

export const MainLayout: React.FC = () => {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [artifactsVisible, setArtifactsVisible] = useState(false);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 768);

  const {
    conversations,
    groupedConversations,
    activeConversationId,
    createConversation,
    switchConversation,
    deleteConversation,
    renameConversation,
    searchQuery,
    setSearchQuery
  } = useConversations();

  const {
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
  } = useChat();

  const {
    artifacts,
    activeArtifactId,
    setActiveArtifactId
  } = useArtifacts(activeConversationId || currentConversationId, messages);

  // 当有新的 artifacts 时，自动展开面板（可选）
  useEffect(() => {
    if (artifacts.length > 0 && !artifactsVisible) {
      // 可以设置自动展开，或者让用户手动点击按钮
      // setArtifactsVisible(true);
    }
  }, [artifacts.length]);

  // 切换对话时关闭 artifacts 面板
  useEffect(() => {
    if (!activeConversationId && !currentConversationId) {
      setArtifactsVisible(false);
    }
  }, [activeConversationId, currentConversationId]);

  const handleSend = () => {
    sendMessage();
  };

  const handleFileAdd = async (file: File) => {
    await addFile(file);
  };

  const hasArtifacts = artifacts.length > 0;

  return (
    <div className="main-layout flex h-screen overflow-hidden">
      {/* 左侧栏 */}
      {(!isMobile || !sidebarCollapsed) && (
        <Sidebar
          conversations={groupedConversations}
          activeConversationId={activeConversationId}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onCreateConversation={createConversation}
          onSelectConversation={switchConversation}
          onDeleteConversation={deleteConversation}
          onRenameConversation={renameConversation}
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
        />
      )}

      {/* 中间主区域 */}
      <div className="main-content flex-1 flex flex-col overflow-hidden relative bg-white">
        {/* Artifacts 切换按钮（只在有 artifacts 时显示） */}
        {hasArtifacts && (
          <button
            className={`absolute top-4 right-4 z-10 px-3 py-2 rounded-lg shadow-md transition-all ${
              artifactsVisible
                ? 'bg-blue-500 text-white hover:bg-blue-600'
                : 'bg-white text-gray-700 hover:bg-gray-100 border border-gray-300'
            }`}
            onClick={() => setArtifactsVisible(!artifactsVisible)}
            title={artifactsVisible ? '隐藏报告' : '查看报告'}
          >
            {artifactsVisible ? '隐藏报告' : `查看报告 (${artifacts.length})`}
          </button>
        )}

        {/* 内容容器：限制最大宽度并居中，左右留白 */}
        <div className="content-wrapper flex-1 flex flex-col overflow-hidden relative">
          <div className="content-container mx-auto w-full max-w-3xl px-4 sm:px-6 lg:px-8 flex-1 flex flex-col overflow-hidden pb-32">
            <MessageList messages={messages} isStreaming={isStreaming} />
          </div>
        </div>

        {/* 输入框：固定在主内容区域底部，悬浮效果 */}
        <div className="chat-input-wrapper absolute bottom-0 left-0 right-0 z-30">
          {/* 渐变背景层，模拟悬浮效果 */}
          <div className="absolute inset-0 bg-gradient-to-t from-white via-white/95 to-transparent pointer-events-none"></div>
          
          <div className="relative flex justify-center pb-4 pt-2">
            <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
              <ChatInput
                input={input}
                setInput={setInput}
                files={files}
                onSend={handleSend}
                onAddFile={handleFileAdd}
                onRemoveFile={removeFile}
                disabled={isSending}
              />
            </div>
          </div>
        </div>
      </div>

      {/* 右侧 Artifacts 面板（只在有 artifacts 且 visible 时显示） */}
      {hasArtifacts && artifactsVisible && (
        <div className={`artifacts-container ${isMobile ? 'fixed inset-0 z-50 bg-white' : 'w-96'}`}>
          <ArtifactsPanel
            artifacts={artifacts}
            activeArtifactId={activeArtifactId}
            onSelectArtifact={setActiveArtifactId}
            onClose={() => setArtifactsVisible(false)}
          />
        </div>
      )}
    </div>
  );
};

