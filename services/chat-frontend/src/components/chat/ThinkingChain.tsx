// 思考和工具调用链显示组件
import React, { useState } from 'react';
import { Message } from '@/types/chat';

interface ThinkingChainProps {
  message: Message;
}

export const ThinkingChain: React.FC<ThinkingChainProps> = ({ message }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const hasThinking = message.thinkingSteps && message.thinkingSteps.length > 0;
  const hasToolCalls = message.toolCallsChain && message.toolCallsChain.length > 0;

  if (!hasThinking && !hasToolCalls) {
    return null;
  }

  return (
    <div className="thinking-chain mt-3 border-t border-gray-200 pt-3">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between text-sm text-gray-600 hover:text-gray-800 transition-colors"
      >
        <span className="flex items-center gap-2">
          <span>{isExpanded ? '▼' : '▶'}</span>
          <span>思考和调用过程</span>
          {hasThinking && (
            <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded">
              {message.thinkingSteps?.length} 步思考
            </span>
          )}
          {hasToolCalls && (
            <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">
              {message.toolCallsChain?.length} 个工具调用
            </span>
          )}
        </span>
      </button>

      {isExpanded && (
        <div className="mt-3 space-y-4">
          {/* 思考步骤 */}
          {hasThinking && (
            <div className="thinking-steps">
              <h4 className="text-xs font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <span>💭</span> 思考过程
              </h4>
              <div className="space-y-2 pl-4 border-l-2 border-blue-200">
                {message.thinkingSteps?.map((step, index) => (
                  <div
                    key={index}
                    className="text-xs text-gray-600 bg-blue-50 p-2 rounded"
                  >
                    <div className="font-mono whitespace-pre-wrap">{step}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 工具调用链 */}
          {hasToolCalls && (
            <div className="tool-calls-chain">
              <h4 className="text-xs font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <span>🔧</span> 工具调用链
              </h4>
              <div className="space-y-3 pl-4 border-l-2 border-green-200">
                {message.toolCallsChain?.map((toolCall, index) => (
                  <div
                    key={index}
                    className="bg-green-50 p-3 rounded border border-green-200"
                  >
                    <div className="flex items-center gap-2 mb-2">
                      <span className="text-xs font-semibold text-green-800">
                        {toolCall.tool_name}
                      </span>
                      <span
                        className={`text-xs px-2 py-0.5 rounded ${
                          toolCall.status === 'completed'
                            ? 'bg-green-200 text-green-800'
                            : toolCall.status === 'error'
                            ? 'bg-red-200 text-red-800'
                            : 'bg-yellow-200 text-yellow-800'
                        }`}
                      >
                        {toolCall.status === 'completed'
                          ? '已完成'
                          : toolCall.status === 'error'
                          ? '错误'
                          : '进行中'}
                      </span>
                    </div>

                    {/* 输入参数 */}
                    {toolCall.input && Object.keys(toolCall.input).length > 0 && (
                      <div className="mb-2">
                        <div className="text-xs font-semibold text-gray-600 mb-1">
                          输入参数:
                        </div>
                        <pre className="text-xs bg-white p-2 rounded border overflow-x-auto">
                          {JSON.stringify(toolCall.input, null, 2)}
                        </pre>
                      </div>
                    )}

                    {/* 输出结果 */}
                    {toolCall.output && (
                      <div>
                        <div className="text-xs font-semibold text-gray-600 mb-1">
                          输出结果:
                        </div>
                        <pre className="text-xs bg-white p-2 rounded border overflow-x-auto max-h-48 overflow-y-auto">
                          {typeof toolCall.output === 'string'
                            ? toolCall.output
                            : JSON.stringify(toolCall.output, null, 2)}
                        </pre>
                      </div>
                    )}

                    {/* 错误信息 */}
                    {toolCall.error && (
                      <div className="text-xs text-red-600 mt-2">
                        错误: {toolCall.error}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

