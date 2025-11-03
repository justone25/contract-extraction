// 对话管理 Hook
import { useState, useMemo, useCallback } from 'react';
import { Conversation, ConversationGroup } from '@/types/conversation';

const STORAGE_KEY = 'chat_conversations';

function loadConversations(): Conversation[] {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored ? JSON.parse(stored) : [];
  } catch {
    return [];
  }
}

function saveConversations(conversations: Conversation[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
  } catch (error) {
    console.error('Failed to save conversations:', error);
  }
}

export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>(loadConversations());
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  // 保存到本地存储
  const updateConversations = useCallback((newConversations: Conversation[]) => {
    setConversations(newConversations);
    saveConversations(newConversations);
  }, []);

  // 创建新对话
  const createConversation = useCallback(() => {
    const newConversation: Conversation = {
      id: Date.now().toString(),
      title: '新对话',
      preview: '',
      updatedAt: new Date(),
      messageCount: 0,
      createdAt: new Date()
    };
    const updated = [newConversation, ...conversations];
    updateConversations(updated);
    setActiveConversationId(newConversation.id);
    return newConversation.id;
  }, [conversations, updateConversations]);

  // 切换对话
  const switchConversation = useCallback((id: string) => {
    setActiveConversationId(id);
  }, []);

  // 删除对话
  const deleteConversation = useCallback((id: string) => {
    const updated = conversations.filter(c => c.id !== id);
    updateConversations(updated);
    if (activeConversationId === id) {
      const nextId = updated.length > 0 ? updated[0].id : null;
      setActiveConversationId(nextId);
    }
  }, [conversations, activeConversationId, updateConversations]);

  // 重命名对话
  const renameConversation = useCallback((id: string, title: string) => {
    const updated = conversations.map(c =>
      c.id === id ? { ...c, title, updatedAt: new Date() } : c
    );
    updateConversations(updated);
  }, [conversations, updateConversations]);

  // 搜索过滤
  const filteredConversations = useMemo(() => {
    if (!searchQuery) return conversations;
    const query = searchQuery.toLowerCase();
    return conversations.filter(c =>
      c.title.toLowerCase().includes(query) ||
      c.preview.toLowerCase().includes(query)
    );
  }, [conversations, searchQuery]);

  // 分组对话
  const groupedConversations = useMemo(() => {
    const groups = {
      today: [] as Conversation[],
      yesterday: [] as Conversation[],
      thisWeek: [] as Conversation[],
      earlier: [] as Conversation[]
    };

    const now = new Date();
    filteredConversations.forEach(conv => {
      const diff = now.getTime() - new Date(conv.updatedAt).getTime();
      const days = diff / (1000 * 60 * 60 * 24);

      if (days < 1) groups.today.push(conv);
      else if (days < 2) groups.yesterday.push(conv);
      else if (days < 7) groups.thisWeek.push(conv);
      else groups.earlier.push(conv);
    });

    return [
      { label: '今天', conversations: groups.today },
      { label: '昨天', conversations: groups.yesterday },
      { label: '本周', conversations: groups.thisWeek },
      { label: '更早', conversations: groups.earlier }
    ].filter(g => g.conversations.length > 0);
  }, [filteredConversations]);

  return {
    conversations: filteredConversations,
    groupedConversations,
    activeConversationId,
    createConversation,
    switchConversation,
    deleteConversation,
    renameConversation,
    searchQuery,
    setSearchQuery
  };
}

