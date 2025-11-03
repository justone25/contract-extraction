import React, { useState, useEffect, useRef } from 'react';

/**
 * ContractAgent - 实时流式合同分析组件
 *
 * 使用示例:
 * <ContractAgent
 *   apiUrl="http://localhost:8006"
 *   onAnalysisComplete={(result) => console.log('分析完成', result)}
 * />
 */
const ContractAgent = ({
  apiUrl = 'http://localhost:8006',
  onAnalysisComplete,
  onAnalysisError,
  className = ''
}) => {
  // 状态管理
  const [status, setStatus] = useState('idle'); // idle, processing, completed, error
  const [message, setMessage] = useState('请帮我分析这个借款合同，提取关键字段，进行规则校验，并评估相关风险。');
  const [businessId, setBusinessId] = useState('TEST_DOC_001');
  const [thinkingSteps, setThinkingSteps] = useState([]);
  const [toolCalls, setToolCalls] = useState({});
  const [response, setResponse] = useState('');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [conversationId, setConversationId] = useState('');
  const [messageId, setMessageId] = useState('');

  // 引用
  const eventSourceRef = useRef(null);
  const responseEndRef = useRef(null);

  // 自动滚动到响应内容底部
  useEffect(() => {
    responseEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [response]);

  // 组件卸载时清理连接
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  // 重置状态
  const resetState = () => {
    setStatus('idle');
    setThinkingSteps([]);
    setToolCalls({});
    setResponse('');
    setProgress(0);
    setError('');
    setConversationId('');
    setMessageId('');
  };

  // 开始分析
  const startAnalysis = async () => {
    if (!message.trim()) {
      setError('请输入分析需求');
      return;
    }

    resetState();
    setStatus('processing');

    try {
      // 发送分析请求
      const response = await fetch(`${apiUrl}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: message.trim(),
          business_id: businessId.trim() || undefined,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      setConversationId(data.conversation_id);
      setMessageId(data.message_id);

      // 建立SSE连接
      connectSSE(data.sse_url);

    } catch (err) {
      console.error('分析请求失败:', err);
      setError(err.message);
      setStatus('error');
      onAnalysisError?.(err);
    }
  };

  // 建立SSE连接
  const connectSSE = (sseUrl) => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    eventSourceRef.current = new EventSource(`${apiUrl}${sseUrl}`);

    eventSourceRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleSSEEvent(data);
      } catch (err) {
        console.error('解析SSE数据失败:', err);
      }
    };

    eventSourceRef.current.onerror = (err) => {
      console.error('SSE连接错误:', err);
      if (eventSourceRef.current.readyState === EventSource.CLOSED) {
        setError('连接已断开，请重试');
        setStatus('error');
      }
    };
  };

  // 处理SSE事件
  const handleSSEEvent = (data) => {
    switch (data.type) {
      case 'thinking':
        handleThinkingEvent(data);
        break;

      case 'tool_call_start':
        handleToolStartEvent(data);
        break;

      case 'tool_call_end':
        handleToolEndEvent(data);
        break;

      case 'response':
        handleResponseEvent(data);
        break;

      case 'complete':
        handleCompleteEvent(data);
        break;

      case 'error':
        handleErrorEvent(data);
        break;

      default:
        console.log('未知事件类型:', data.type);
    }
  };

  // 处理思考事件
  const handleThinkingEvent = (data) => {
    setThinkingSteps(prev => [...prev, {
      step: data.step_number,
      content: data.content,
      timestamp: data.timestamp
    }]);
    setProgress((data.step_number / 5) * 100); // 假设总共5个思考步骤
  };

  // 处理工具开始事件
  const handleToolStartEvent = (data) => {
    setToolCalls(prev => ({
      ...prev,
      [data.tool_name]: {
        name: data.tool_name,
        status: 'processing',
        startTime: data.timestamp,
        result: ''
      }
    }));
  };

  // 处理工具完成事件
  const handleToolEndEvent = (data) => {
    setToolCalls(prev => ({
      ...prev,
      [data.tool_name]: {
        ...prev[data.tool_name],
        status: 'completed',
        endTime: data.timestamp,
        result: data.result
      }
    }));
  };

  // 处理响应事件
  const handleResponseEvent = (data) => {
    setResponse(prev => prev + data.content);
  };

  // 处理完成事件
  const handleCompleteEvent = (data) => {
    setStatus('completed');
    setProgress(100);
    onAnalysisComplete?.({
      conversationId,
      messageId,
      response,
      thinkingSteps,
      toolCalls
    });
  };

  // 处理错误事件
  const handleErrorEvent = (data) => {
    const errorMessage = data.error || data.content;
    setError(errorMessage);
    setStatus('error');
    onAnalysisError?.(new Error(errorMessage));
  };

  // 渲染思考步骤
  const renderThinkingSteps = () => {
    if (thinkingSteps.length === 0) {
      return <div className="text-gray-500 text-center py-4">等待开始分析...</div>;
    }

    return (
      <div className="space-y-2">
        {thinkingSteps.map((step, index) => (
          <div
            key={index}
            className="bg-blue-50 border-l-4 border-blue-500 p-3 rounded-r animate-fade-in"
          >
            <div className="text-sm text-blue-600 font-medium">
              步骤 {step.step}/5
            </div>
            <div className="text-gray-700">{step.content}</div>
          </div>
        ))}
      </div>
    );
  };

  // 渲染工具调用
  const renderToolCalls = () => {
    const tools = Object.values(toolCalls);
    if (tools.length === 0) {
      return <div className="text-gray-500 text-center py-4">等待工具调用...</div>;
    }

    return (
      <div className="space-y-3">
        {tools.map((tool, index) => (
          <div
            key={tool.name}
            className={`p-4 rounded-lg border-2 transition-all duration-300 ${
              tool.status === 'processing'
                ? 'border-yellow-300 bg-yellow-50'
                : 'border-green-300 bg-green-50'
            }`}
          >
            <div className="flex items-center space-x-3">
              <div className="text-2xl">
                {tool.status === 'processing' ? '⚙️' : '✅'}
              </div>
              <div className="flex-1">
                <div className="font-medium text-gray-800">{tool.name}</div>
                <div className="text-sm text-gray-600">
                  {tool.status === 'processing' ? (
                    <span>执行中<span className="animate-pulse">...</span></span>
                  ) : (
                    '执行完成'
                  )}
                </div>
                {tool.result && (
                  <div className="mt-2 text-sm text-gray-700 bg-white bg-opacity-60 p-2 rounded">
                    {tool.result}
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  };

  // 渲染响应内容 (简单Markdown处理)
  const renderResponse = () => {
    if (!response) {
      return <div className="text-gray-500 text-center py-8">分析结果将在这里实时显示...</div>;
    }

    // 简单的Markdown渲染
    const processedText = response
      .replace(/^# (.*$)/gim, '<h1 class="text-2xl font-bold mt-4 mb-2">$1</h1>')
      .replace(/^## (.*$)/gim, '<h2 class="text-xl font-semibold mt-3 mb-2">$1</h2>')
      .replace(/^### (.*$)/gim, '<h3 class="text-lg font-medium mt-2 mb-1">$1</h3>')
      .replace(/^\* (.*$)/gim, '<li class="ml-4">• $1</li>')
      .replace(/^- (.*$)/gim, '<li class="ml-4">• $1</li>')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>');

    return (
      <div
        className="prose prose-sm max-w-none"
        dangerouslySetInnerHTML={{ __html: processedText }}
      />
    );
  };

  // 获取状态指示器样式
  const getStatusIndicator = () => {
    const statusConfig = {
      idle: { color: 'gray', text: '准备就绪', icon: '⚪' },
      processing: { color: 'yellow', text: '正在分析', icon: '🟡' },
      completed: { color: 'green', text: '分析完成', icon: '🟢' },
      error: { color: 'red', text: '分析出错', icon: '🔴' }
    };

    const config = statusConfig[status];
    return (
      <div className={`inline-flex items-center space-x-2 px-3 py-1 rounded-full text-sm bg-${config.color}-100 text-${config.color}-800`}>
        <span>{config.icon}</span>
        <span>{config.text}</span>
      </div>
    );
  };

  return (
    <div className={`max-w-6xl mx-auto p-6 ${className}`}>
      <style jsx>{`
        @keyframes fade-in {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .animate-fade-in {
          animation: fade-in 0.5s ease-out;
        }
      `}</style>

      {/* 头部 */}
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">🤖 Contract Agent</h1>
        <p className="text-gray-600">实时智能合同分析系统 - 第二阶段修复版本</p>
        <div className="mt-4">{getStatusIndicator()}</div>
      </div>

      {/* 进度条 */}
      <div className="mb-6">
        <div className="w-full bg-gray-200 rounded-full h-3">
          <div
            className="bg-gradient-to-r from-blue-500 to-purple-600 h-3 rounded-full transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
        <div className="text-center text-sm text-gray-600 mt-2">{Math.round(progress)}%</div>
      </div>

      {/* 输入区域 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              业务编号 (可选)
            </label>
            <input
              type="text"
              value={businessId}
              onChange={(e) => setBusinessId(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="例如: BIZ2024001"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              分析需求
            </label>
            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              rows={4}
              placeholder="请描述您需要分析的合同内容或要求..."
            />
          </div>

          <button
            onClick={startAnalysis}
            disabled={status === 'processing'}
            className={`w-full py-3 px-4 rounded-md font-medium transition-all duration-200 ${
              status === 'processing'
                ? 'bg-gray-400 cursor-not-allowed'
                : 'bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white hover:shadow-lg transform hover:-translate-y-0.5'
            }`}
          >
            {status === 'processing' ? '⏳ 分析中...' : '🚀 开始分析'}
          </button>
        </div>

        {/* 思考过程 */}
        <div className="bg-white rounded-lg shadow-md p-4">
          <h3 className="text-lg font-semibold mb-3 flex items-center">
            🧠 AI 思考过程
          </h3>
          {renderThinkingSteps()}
        </div>
      </div>

      {/* 工具调用追踪 */}
      <div className="bg-white rounded-lg shadow-md p-4 mb-6">
        <h3 className="text-lg font-semibold mb-3 flex items-center">
          🛠️ 工具调用追踪
        </h3>
        {renderToolCalls()}
      </div>

      {/* 分析结果 */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-semibold mb-4 flex items-center">
          📊 分析结果
        </h3>
        <div className="min-h-[200px]">
          {renderResponse()}
          <div ref={responseEndRef} />
        </div>
      </div>

      {/* 错误显示 */}
      {error && (
        <div className="mt-4 bg-red-50 border border-red-200 rounded-md p-4">
          <div className="flex items-center">
            <span className="text-red-500 mr-2">❌</span>
            <div>
              <h4 className="text-red-800 font-medium">分析过程中出现错误</h4>
              <p className="text-red-600 text-sm mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* 调试信息 (开发环境) */}
      {process.env.NODE_ENV === 'development' && (
        <div className="mt-6 bg-gray-100 rounded-lg p-4">
          <h4 className="font-medium mb-2">调试信息</h4>
          <div className="text-sm text-gray-600 space-y-1">
            <div>会话ID: {conversationId}</div>
            <div>消息ID: {messageId}</div>
            <div>状态: {status}</div>
            <div>思考步骤: {thinkingSteps.length}</div>
            <div>工具调用: {Object.keys(toolCalls).length}</div>
            <div>响应长度: {response.length} 字符</div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ContractAgent;