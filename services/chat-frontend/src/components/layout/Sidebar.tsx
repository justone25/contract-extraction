import React from 'react';
import { ConversationGroup } from '@/types/conversation';
import { ConversationItem } from '../common/ConversationItem';

interface SidebarProps {
  conversations: ConversationGroup[];
  activeConversationId: string | null;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  onCreateConversation: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onRenameConversation: (id: string, title: string) => void;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  conversations,
  activeConversationId,
  searchQuery,
  onSearchChange,
  onCreateConversation,
  onSelectConversation,
  onDeleteConversation,
  onRenameConversation,
  collapsed = false,
  onToggleCollapse
}) => {
  return (
    <div className={`sidebar flex flex-col h-full bg-gray-50 border-r border-gray-200 ${collapsed ? 'w-16' : 'w-64'}`}>
      {/* 顶部 */}
      <div className="sidebar-header p-4 border-b border-gray-200 flex items-center gap-2">
        {!collapsed && (
          <button
            className="new-chat-btn flex-1 px-4 py-2 bg-accent text-white rounded-lg hover:bg-accent-hover"
            onClick={onCreateConversation}
          >
            + 新对话
          </button>
        )}
        {onToggleCollapse && (
          <button
            className="sidebar-toggle p-2 hover:bg-gray-100 rounded"
            onClick={onToggleCollapse}
          >
            {collapsed ? '→' : '←'}
          </button>
        )}
      </div>

      {/* 搜索框 */}
      {!collapsed && (
        <div className="sidebar-search p-4 border-b border-gray-200">
          <input
            type="text"
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
            placeholder="搜索对话..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
          />
        </div>
      )}

      {/* 对话列表 */}
      <div className="conversation-list flex-1 overflow-y-auto">
        {!collapsed && conversations.map(group => (
          <div key={group.label} className="conversation-group">
            <div className="group-label px-4 py-2 text-xs font-semibold text-gray-500 uppercase">
              {group.label}
            </div>
            {group.conversations.map(conversation => (
              <ConversationItem
                key={conversation.id}
                conversation={conversation}
                isActive={conversation.id === activeConversationId}
                onClick={() => onSelectConversation(conversation.id)}
                onDelete={() => onDeleteConversation(conversation.id)}
                onRename={(name) => onRenameConversation(conversation.id, name)}
              />
            ))}
          </div>
        ))}
      </div>

      {/* 底部 */}
      {!collapsed && (
        <div className="sidebar-footer p-4 border-t border-gray-200">
          <button className="w-full px-4 py-2 text-left hover:bg-gray-100 rounded">
            ⚙️ 设置
          </button>
        </div>
      )}
    </div>
  );
};

