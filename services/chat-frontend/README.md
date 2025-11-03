# Chat Frontend

合同校验助手前端界面，模仿 ChatGPT 的三栏布局设计。

## 功能特性

- **三栏布局**: 左侧对话历史、中间聊天区域、右侧 Artifacts 展示
- **流式响应**: 支持 SSE 流式显示 Agent 响应
- **文件上传**: 支持上传 PDF、Word、图片等文件
- **HTML 渲染**: 支持在右侧面板渲染 HTML 报告
- **对话管理**: 支持创建、删除、重命名对话
- **响应式设计**: 适配桌面端、平板端和移动端

## 快速开始

### 安装依赖

```bash
cd services/chat-frontend
npm install
```

### 启动开发服务器

```bash
npm run dev
```

访问: http://localhost:3000

### 构建生产版本

```bash
npm run build
```

### 预览生产构建

```bash
npm run preview
```

## 项目结构

```
chat-frontend/
├── src/
│   ├── components/
│   │   ├── layout/          # 布局组件
│   │   │   ├── MainLayout.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── ArtifactsPanel.tsx
│   │   ├── chat/            # 聊天组件
│   │   │   ├── ChatMessage.tsx
│   │   │   ├── ChatInput.tsx
│   │   │   └── MessageList.tsx
│   │   ├── artifacts/       # Artifacts 渲染器
│   │   │   ├── HTMLRenderer.tsx
│   │   │   ├── JSONRenderer.tsx
│   │   │   └── TableRenderer.tsx
│   │   └── common/          # 通用组件
│   │       └── ConversationItem.tsx
│   ├── hooks/               # React Hooks
│   │   ├── useChat.ts
│   │   ├── useSSE.ts
│   │   ├── useConversations.ts
│   │   └── useArtifacts.ts
│   ├── services/            # API 服务
│   │   └── api.ts
│   ├── types/               # TypeScript 类型
│   │   ├── chat.ts
│   │   └── conversation.ts
│   ├── styles/              # 样式文件
│   │   └── index.css
│   ├── App.tsx
│   └── main.tsx
├── package.json
├── vite.config.ts
└── tailwind.config.js
```

## 配置

### API 地址配置

在 `vite.config.ts` 中配置代理，或通过环境变量设置：

```bash
VITE_API_BASE_URL=http://localhost:8006
```

## 使用说明

### 创建新对话

点击左侧栏的"新对话"按钮创建新对话。

### 发送消息

1. 在输入框输入消息
2. 可选：上传文件（点击 📎 按钮）
3. 按 Enter 发送（Shift+Enter 换行）

### 查看 Artifacts

当 Agent 返回结构化结果（报告、字段、规则）时，会自动显示在右侧面板。

### 管理对话

- **重命名**: 悬停对话项，点击 ✏️ 按钮
- **删除**: 悬停对话项，点击 🗑️ 按钮
- **搜索**: 在搜索框输入关键词

## 技术栈

- **React 18**: UI 框架
- **TypeScript**: 类型安全
- **Vite**: 构建工具
- **Tailwind CSS**: 样式框架
- **React Markdown**: Markdown 渲染

## 开发

### 添加新组件

在 `src/components` 下创建新组件。

### 添加新 Hook

在 `src/hooks` 下创建新 Hook。

### 样式定制

修改 `tailwind.config.js` 自定义主题颜色。

## 故障排查

### 无法连接到后端

1. 检查后端服务是否运行（http://localhost:8006）
2. 检查 `vite.config.ts` 中的代理配置
3. 检查浏览器控制台错误信息

### SSE 连接失败

1. 检查后端是否支持 SSE
2. 检查防火墙设置
3. 查看浏览器网络面板

### 文件上传失败

1. 检查文件大小限制
2. 检查文件类型是否支持
3. 查看控制台错误信息

