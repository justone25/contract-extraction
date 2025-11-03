// Artifacts 管理 Hook
import { useState, useEffect, useCallback } from 'react';
import { Artifact, HTMLArtifact, JSONArtifact, TableArtifact, Message } from '@/types/chat';

export function useArtifacts(conversationId: string | null, messages: Message[]) {
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [activeArtifactId, setActiveArtifactId] = useState<string | null>(null);

  // 从消息中提取 Artifacts
  const extractArtifactsFromMessage = useCallback((message: Message) => {
    const newArtifacts: Artifact[] = [];

    // 如果消息包含报告 HTML
    if ((message as any).report?.html) {
      const htmlArtifact: HTMLArtifact = {
        id: `artifact-${message.id}-report`,
        type: 'html',
        title: '校验报告',
        content: (message as any).report.html,
        styles: (message as any).report.styles,
        createdAt: new Date(),
        messageId: message.id
      };
      newArtifacts.push(htmlArtifact);
    }

    // 如果消息包含字段结果
    if ((message as any).fields) {
      const fields = (message as any).fields;
      const tableArtifact: TableArtifact = {
        id: `artifact-${message.id}-fields`,
        type: 'table',
        title: '提取字段',
        content: {
          headers: ['字段名', '值', '置信度'],
          rows: fields.map((f: any) => [f.name || f.field_name, f.value || f.standardized_value, f.confidence || 'N/A'])
        },
        createdAt: new Date(),
        messageId: message.id
      };
      newArtifacts.push(tableArtifact);
    }

    // 如果消息包含规则结果
    if ((message as any).rules) {
      const rules = (message as any).rules;
      const tableArtifact: TableArtifact = {
        id: `artifact-${message.id}-rules`,
        type: 'table',
        title: '规则校验结果',
        content: {
          headers: ['规则', '状态', '详情'],
          rows: rules.map((r: any) => [
            r.name || r.rule_code || r.rule_id,
            r.status || r.severity || 'N/A',
            r.detail || r.description || 'N/A'
          ])
        },
        createdAt: new Date(),
        messageId: message.id
      };
      newArtifacts.push(tableArtifact);
    }

    if (newArtifacts.length > 0) {
      setArtifacts(prev => [...prev, ...newArtifacts]);
      if (!activeArtifactId) {
        setActiveArtifactId(newArtifacts[0].id);
      }
    }
  }, [activeArtifactId]);

  // 监听消息变化，提取 Artifacts
  useEffect(() => {
    messages.forEach(msg => {
      if (msg.role === 'assistant' && msg.content) {
        // 尝试从消息内容中提取结构化数据
        try {
          const content = msg.content;
          // 检查是否包含 JSON 数据
          const jsonMatch = content.match(/\{[\s\S]*\}/);
          if (jsonMatch) {
            const data = JSON.parse(jsonMatch[0]);
            if (data.fields || data.rules || data.report) {
              extractArtifactsFromMessage({ ...msg, ...data } as any);
            }
          }
        } catch {
          // 忽略解析错误
        }
      }
    });
  }, [messages, extractArtifactsFromMessage]);

  // 切换对话时清空 Artifacts
  useEffect(() => {
    if (!conversationId) {
      setArtifacts([]);
      setActiveArtifactId(null);
    }
  }, [conversationId]);

  return {
    artifacts,
    activeArtifactId,
    setActiveArtifactId,
    extractArtifactsFromMessage
  };
}

