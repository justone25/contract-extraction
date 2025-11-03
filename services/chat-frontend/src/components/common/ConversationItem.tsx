import React, { useState } from 'react';
import { Conversation } from '@/types/conversation';

interface ConversationItemProps {
  conversation: Conversation;
  isActive: boolean;
  onClick: () => void;
  onDelete: () => void;
  onRename: (name: string) => void;
}

export const ConversationItem: React.FC<ConversationItemProps> = ({
  conversation,
  isActive,
  onClick,
  onDelete,
  onRename
}) => {
  const [isHovered, setIsHovered] = useState(false);
  const [isRenaming, setIsRenaming] = useState(false);
  const [editTitle, setEditTitle] = useState(conversation.title);

  const handleRename = () => {
    if (editTitle.trim()) {
      onRename(editTitle.trim());
    }
    setIsRenaming(false);
  };

  return (
    <div
      className={`conversation-item flex items-center gap-2 p-2 rounded cursor-pointer ${
        isActive ? 'bg-gray-200' : 'hover:bg-gray-100'
      }`}
      onClick={onClick}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className="w-6 h-6 rounded bg-gray-300 flex items-center justify-center">
        💬
      </div>
      <div className="flex-1 min-w-0">
        {isRenaming ? (
          <input
            className="w-full px-1 border rounded"
            value={editTitle}
            onChange={(e) => setEditTitle(e.target.value)}
            onBlur={handleRename}
            onKeyDown={(e) => e.key === 'Enter' && handleRename()}
            autoFocus
            onClick={(e) => e.stopPropagation()}
          />
        ) : (
          <>
            <div className="font-medium truncate">{conversation.title}</div>
            {conversation.preview && (
              <div className="text-xs text-gray-500 truncate">{conversation.preview}</div>
            )}
          </>
        )}
      </div>
      {isHovered && !isRenaming && (
        <div className="flex gap-1">
          <button
            className="p-1 hover:bg-gray-200 rounded"
            onClick={(e) => {
              e.stopPropagation();
              setIsRenaming(true);
            }}
          >
            ✏️
          </button>
          <button
            className="p-1 hover:bg-gray-200 rounded"
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
          >
            🗑️
          </button>
        </div>
      )}
    </div>
  );
};

