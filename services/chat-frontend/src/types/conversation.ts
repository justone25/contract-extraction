// 对话类型
export interface Conversation {
  id: string;
  title: string;
  preview: string;
  updatedAt: Date;
  messageCount: number;
  createdAt: Date;
}

export interface ConversationGroup {
  label: string;
  conversations: Conversation[];
}

