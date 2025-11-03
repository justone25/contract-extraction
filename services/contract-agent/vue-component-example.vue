<template>
  <div class="contract-agent">
    <!-- 头部 -->
    <header class="header">
      <h1>🤖 Contract Agent</h1>
      <p>实时智能合同分析系统 - 第二阶段修复版本</p>
      <div class="status-indicator" :class="status">
        <span class="status-dot"></span>
        <span>{{ statusText }}</span>
      </div>
    </header>

    <!-- 进度条 -->
    <div class="progress-section">
      <div class="progress-bar">
        <div class="progress-fill" :style="{ width: `${progress}%` }"></div>
      </div>
      <div class="progress-text">{{ Math.round(progress) }}%</div>
    </div>

    <!-- 主要内容 -->
    <div class="main-content">
      <!-- 左侧：输入和控制面板 -->
      <div class="left-panel">
        <!-- 输入区域 -->
        <div class="panel input-panel">
          <h2>📝 合同分析请求</h2>

          <div class="input-group">
            <label for="businessId">业务编号 (可选)</label>
            <input
              id="businessId"
              v-model="businessId"
              type="text"
              placeholder="例如: BIZ2024001"
            />
          </div>

          <div class="input-group">
            <label for="message">分析需求</label>
            <textarea
              id="message"
              v-model="message"
              placeholder="请描述您需要分析的合同内容或要求..."
              rows="4"
            ></textarea>
          </div>

          <button
            class="submit-btn"
            :disabled="status === 'processing'"
            @click="startAnalysis"
          >
            {{ status === 'processing' ? '⏳ 分析中...' : '🚀 开始分析' }}
          </button>
        </div>

        <!-- 思考过程面板 -->
        <div class="panel">
          <h2>🧠 AI 思考过程</h2>
          <div class="thinking-container">
            <div v-if="thinkingSteps.length === 0" class="placeholder">
              等待开始分析...
            </div>
            <div
              v-for="(step, index) in thinkingSteps"
              :key="index"
              class="thinking-step"
            >
              <div class="step-indicator">步骤 {{ step.step }}/5</div>
              <div class="step-content">{{ step.content }}</div>
            </div>
          </div>
        </div>

        <!-- 工具调用面板 -->
        <div class="panel">
          <h2>🛠️ 工具调用追踪</h2>
          <div class="tools-container">
            <div v-if="Object.keys(toolCalls).length === 0" class="placeholder">
              等待工具调用...
            </div>
            <div
              v-for="(tool, name) in toolCalls"
              :key="name"
              class="tool-call"
              :class="tool.status"
            >
              <div class="tool-icon">
                {{ tool.status === 'processing' ? '⚙️' : '✅' }}
              </div>
              <div class="tool-info">
                <div class="tool-name">{{ tool.name }}</div>
                <div class="tool-status">
                  {{ tool.status === 'processing' ? '执行中...' : '执行完成' }}
                </div>
                <div v-if="tool.result" class="tool-result">
                  {{ tool.result }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：结果展示面板 -->
      <div class="right-panel">
        <!-- 分析结果 -->
        <div class="panel">
          <h2>📊 分析结果</h2>
          <div class="response-container">
            <div v-if="!response" class="placeholder">
              分析结果将在这里实时显示...
            </div>
            <div v-else class="response-content" v-html="processedResponse"></div>
          </div>
        </div>

        <!-- 事件日志 -->
        <div class="panel">
          <h2>📜 事件日志</h2>
          <div class="log-panel" ref="logPanel">
            <div
              v-for="(log, index) in logs"
              :key="index"
              class="log-entry"
              :class="log.type"
            >
              <span class="log-timestamp">{{ log.timestamp }}</span>
              <span class="log-type" :class="log.type">{{ log.type.toUpperCase() }}</span>
              {{ log.message }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 错误提示 -->
    <div v-if="error" class="error-message">
      <div class="error-content">
        <span class="error-icon">❌</span>
        <div>
          <h4>分析过程中出现错误</h4>
          <p>{{ error }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ContractAgent',
  props: {
    apiUrl: {
      type: String,
      default: 'http://localhost:8006'
    }
  },
  data() {
    return {
      // 状态
      status: 'idle', // idle, processing, completed, error
      message: '请帮我分析这个借款合同，提取关键字段，进行规则校验，并评估相关风险。',
      businessId: 'TEST_DOC_001',

      // 数据
      thinkingSteps: [],
      toolCalls: {},
      response: '',
      progress: 0,
      error: '',
      conversationId: '',
      messageId: '',

      // 日志
      logs: [],

      // SSE连接
      eventSource: null
    };
  },

  computed: {
    statusText() {
      const statusMap = {
        idle: '准备就绪',
        processing: '正在分析',
        completed: '分析完成',
        error: '分析出错'
      };
      return statusMap[this.status];
    },

    processedResponse() {
      if (!this.response) return '';

      // 简单的Markdown处理
      return this.response
        .replace(/^# (.*$)/gim, '<h1>$1</h1>')
        .replace(/^## (.*$)/gim, '<h2>$1</h2>')
        .replace(/^### (.*$)/gim, '<h3>$1</h3>')
        .replace(/^\* (.*$)/gim, '<li>• $1</li>')
        .replace(/^- (.*$)/gim, '<li>• $1</li>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>');
    }
  },

  methods: {
    // 添加日志
    addLog(type, message) {
      const timestamp = new Date().toLocaleTimeString();
      this.logs.push({ timestamp, type, message });

      // 自动滚动到底部
      this.$nextTick(() => {
        if (this.$refs.logPanel) {
          this.$refs.logPanel.scrollTop = this.$refs.logPanel.scrollHeight;
        }
      });
    },

    // 重置状态
    resetState() {
      this.status = 'idle';
      this.thinkingSteps = [];
      this.toolCalls = {};
      this.response = '';
      this.progress = 0;
      this.error = '';
      this.conversationId = '';
      this.messageId = '';

      // 关闭之前的连接
      if (this.eventSource) {
        this.eventSource.close();
        this.eventSource = null;
      }
    },

    // 开始分析
    async startAnalysis() {
      if (!this.message.trim()) {
        this.error = '请输入分析需求';
        return;
      }

      this.resetState();
      this.status = 'processing';

      try {
        this.addLog('INFO', '发送分析请求...');

        // 发送聊天请求
        const response = await fetch(`${this.apiUrl}/chat`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            message: this.message.trim(),
            business_id: this.businessId.trim() || undefined
          })
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        this.conversationId = data.conversation_id;
        this.messageId = data.message_id;

        this.addLog('INFO', `获得消息ID: ${this.messageId}`);

        // 建立SSE连接
        this.connectSSE(data.sse_url);

      } catch (err) {
        console.error('请求失败:', err);
        this.error = `请求失败: ${err.message}`;
        this.status = 'error';
        this.addLog('ERROR', this.error);
      }
    },

    // 建立SSE连接
    connectSSE(sseUrl) {
      if (this.eventSource) {
        this.eventSource.close();
      }

      this.addLog('INFO', '建立SSE连接...');

      this.eventSource = new EventSource(`${this.apiUrl}${sseUrl}`);

      this.eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleSSEEvent(data);
        } catch (err) {
          console.error('解析SSE数据失败:', err);
          this.addLog('ERROR', `数据解析错误: ${err.message}`);
        }
      };

      this.eventSource.onerror = (err) => {
        console.error('SSE连接错误:', err);
        this.addLog('ERROR', 'SSE连接出错');

        if (this.eventSource.readyState === EventSource.CLOSED) {
          this.error = '连接已断开，请重试';
          this.status = 'error';
        }
      };

      this.eventSource.onopen = () => {
        this.addLog('INFO', 'SSE连接已建立');
      };
    },

    // 处理SSE事件
    handleSSEEvent(data) {
      switch (data.type) {
        case 'thinking':
          this.handleThinkingEvent(data);
          break;

        case 'tool_call_start':
          this.handleToolStartEvent(data);
          break;

        case 'tool_call_end':
          this.handleToolEndEvent(data);
          break;

        case 'response':
          this.handleResponseEvent(data);
          break;

        case 'complete':
          this.handleCompleteEvent(data);
          break;

        case 'error':
          this.handleErrorEvent(data);
          break;

        default:
          this.addLog('INFO', `未知事件类型: ${data.type}`);
      }
    },

    // 处理思考事件
    handleThinkingEvent(data) {
      this.thinkingSteps.push({
        step: data.step_number,
        content: data.content,
        timestamp: data.timestamp
      });

      this.progress = (data.step_number / 5) * 100; // 假设总共5个思考步骤
      this.addLog('thinking', `思考步骤 ${data.step_number}: ${data.content}`);
    },

    // 处理工具开始事件
    handleToolStartEvent(data) {
      this.$set(this.toolCalls, data.tool_name, {
        name: data.tool_name,
        status: 'processing',
        startTime: data.timestamp,
        result: ''
      });

      this.addLog('tool', `开始调用工具: ${data.tool_name}`);
    },

    // 处理工具完成事件
    handleToolEndEvent(data) {
      if (this.toolCalls[data.tool_name]) {
        this.$set(this.toolCalls[data.tool_name], {
          ...this.toolCalls[data.tool_name],
          status: 'completed',
          endTime: data.timestamp,
          result: data.result
        });

        this.addLog('tool', `工具完成: ${data.tool_name} - ${data.result.substring(0, 50)}...`);
      }
    },

    // 处理响应事件
    handleResponseEvent(data) {
      this.response += data.content;
      this.addLog('response', `收到响应片段: ${data.content.substring(0, 30)}...`);
    },

    // 处理完成事件
    handleCompleteEvent(data) {
      this.status = 'completed';
      this.progress = 100;
      this.addLog('complete', '分析流程完成');

      // 触发完成事件
      this.$emit('analysis-complete', {
        conversationId: this.conversationId,
        messageId: this.messageId,
        response: this.response,
        thinkingSteps: this.thinkingSteps,
        toolCalls: this.toolCalls
      });
    },

    // 处理错误事件
    handleErrorEvent(data) {
      const errorMessage = data.error || data.content;
      this.error = errorMessage;
      this.status = 'error';
      this.addLog('ERROR', errorMessage);

      // 触发错误事件
      this.$emit('analysis-error', new Error(errorMessage));
    }
  },

  mounted() {
    this.addLog('INFO', '组件已挂载，系统就绪');
  },

  beforeDestroy() {
    // 清理SSE连接
    if (this.eventSource) {
      this.eventSource.close();
    }
  }
};
</script>

<style scoped>
.contract-agent {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

.header {
  text-align: center;
  margin-bottom: 30px;
}

.header h1 {
  font-size: 2.5rem;
  margin-bottom: 10px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.header p {
  color: #666;
  font-size: 1.1rem;
}

.status-indicator {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 0.9rem;
  margin-top: 15px;
}

.status-indicator.idle {
  background: #e9ecef;
  color: #666;
}

.status-indicator.processing {
  background: #fff3cd;
  color: #856404;
}

.status-indicator.completed {
  background: #d4edda;
  color: #155724;
}

.status-indicator.error {
  background: #f8d7da;
  color: #721c24;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.progress-section {
  margin-bottom: 30px;
}

.progress-bar {
  background: #e9ecef;
  border-radius: 10px;
  height: 8px;
  overflow: hidden;
}

.progress-fill {
  background: linear-gradient(90deg, #667eea, #764ba2);
  height: 100%;
  transition: width 0.5s ease;
}

.progress-text {
  text-align: center;
  margin-top: 8px;
  color: #666;
  font-size: 0.9rem;
}

.main-content {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

@media (max-width: 768px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

.panel {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  margin-bottom: 20px;
}

.panel h2 {
  color: #333;
  margin-bottom: 15px;
  font-size: 1.3rem;
  display: flex;
  align-items: center;
  gap: 8px;
}

.input-group {
  margin-bottom: 15px;
}

.input-group label {
  display: block;
  margin-bottom: 5px;
  color: #555;
  font-weight: 500;
}

.input-group input,
.input-group textarea {
  width: 100%;
  padding: 12px;
  border: 2px solid #e1e5e9;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.3s;
}

.input-group input:focus,
.input-group textarea:focus {
  outline: none;
  border-color: #667eea;
}

.submit-btn {
  width: 100%;
  padding: 12px 24px;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  cursor: pointer;
  transition: all 0.3s;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
}

.submit-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
}

.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.thinking-step {
  background: #f8f9ff;
  border-left: 4px solid #667eea;
  padding: 12px;
  margin-bottom: 8px;
  border-radius: 0 8px 8px 0;
  animation: fadeIn 0.5s;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.step-indicator {
  font-size: 0.9rem;
  color: #667eea;
  font-weight: 600;
  margin-bottom: 4px;
}

.step-content {
  color: #333;
}

.tool-call {
  border-radius: 8px;
  padding: 15px;
  margin-bottom: 12px;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  transition: all 0.3s;
}

.tool-call.processing {
  background: #fffbf0;
  border: 2px solid #ffc107;
}

.tool-call.completed {
  background: #f8fff8;
  border: 2px solid #28a745;
}

.tool-icon {
  font-size: 1.5rem;
  min-width: 30px;
}

.tool-info {
  flex: 1;
}

.tool-name {
  font-weight: 600;
  color: #333;
  margin-bottom: 4px;
}

.tool-status {
  font-size: 0.9rem;
  color: #666;
}

.tool-result {
  margin-top: 8px;
  padding: 8px;
  background: rgba(255,255,255,0.8);
  border-radius: 4px;
  font-size: 0.9rem;
  color: #555;
}

.response-container {
  background: #fafafa;
  border-radius: 8px;
  padding: 20px;
  min-height: 300px;
  max-height: 500px;
  overflow-y: auto;
}

.response-content {
  line-height: 1.6;
  color: #333;
}

.response-content h1,
.response-content h2,
.response-content h3 {
  margin: 15px 0 10px 0;
  color: #2c3e50;
}

.response-content ul {
  margin: 10px 0 10px 20px;
}

.response-content li {
  margin: 5px 0;
}

.log-panel {
  background: #1e1e1e;
  color: #f0f0f0;
  border-radius: 8px;
  padding: 15px;
  font-family: 'Courier New', monospace;
  font-size: 0.85rem;
  max-height: 250px;
  overflow-y: auto;
}

.log-entry {
  margin-bottom: 4px;
  animation: fadeInLog 0.3s;
}

@keyframes fadeInLog {
  to { opacity: 1; }
}

.log-timestamp {
  color: #888;
  margin-right: 8px;
}

.log-type {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 0.8rem;
  margin-right: 8px;
  font-weight: 600;
}

.log-type.thinking { background: #4a90e2; }
.log-type.tool { background: #f5a623; }
.log-type.response { background: #7ed321; }
.log-type.complete { background: #50e3c2; }
.log-type.error { background: #d0021b; }

.placeholder {
  color: #999;
  text-align: center;
  padding: 20px;
}

.error-message {
  margin-top: 20px;
}

.error-content {
  background: #f8d7da;
  border: 1px solid #f5c6cb;
  border-radius: 8px;
  padding: 15px;
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.error-icon {
  font-size: 1.2rem;
}

.error-content h4 {
  color: #721c24;
  margin: 0 0 5px 0;
}

.error-content p {
  color: #721c24;
  margin: 0;
  font-size: 0.9rem;
}
</style>