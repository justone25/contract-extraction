# ConversationId和业务编号处理修复总结

## 修复日期
2025-01-27

## 问题概述

1. **前端ConversationId没有传递给接口**：导致agent认为每次都是新session
2. **文件上传时默认给临时业务编号**：用户希望不要给默认临时业务编号，置空，然后在后续问答中要求用户提供

## 修复内容

### 1. 修复前端ConversationId传递问题 ✅

**文件**: `contract-extraction/services/chat-frontend/src/hooks/useChat.ts`

**问题**: 
- `currentConversationId`没有持久化，刷新页面后会丢失
- 虽然代码支持传递conversation_id，但可能在某些情况下没有正确传递

**修复**:
- 添加localStorage持久化机制，保存和加载conversation_id
- 创建`loadConversationId()`和`saveConversationId()`函数
- 包装`setCurrentConversationId`，确保每次更新时都保存到localStorage
- 初始化时从localStorage加载conversation_id

**关键代码**:
```typescript
const CONVERSATION_ID_STORAGE_KEY = 'chat_current_conversation_id';

function loadConversationId(): string | null {
  try {
    return localStorage.getItem(CONVERSATION_ID_STORAGE_KEY);
  } catch {
    return null;
  }
}

function saveConversationId(conversationId: string | null) {
  try {
    if (conversationId) {
      localStorage.setItem(CONVERSATION_ID_STORAGE_KEY, conversationId);
    } else {
      localStorage.removeItem(CONVERSATION_ID_STORAGE_KEY);
    }
  } catch (error) {
    console.error('Failed to save conversation_id:', error);
  }
}
```

### 2. 修改前端文件上传逻辑 ✅

**文件**: `contract-extraction/services/chat-frontend/src/hooks/useChat.ts`

**修复**:
- 移除自动生成临时business_id的逻辑（`CHAT_${currentConversationId}` 或 `TEMP_${Date.now()}`）
- 从用户输入中提取业务编号（如果用户在上传文件时提供了）
- 如果没有找到业务编号，保持为空字符串
- 允许business_id为空传递给document-ingestor

**关键代码**:
```typescript
// 从用户消息中提取业务编号（如果用户在上传文件时提供了）
let businessId = '';

// 尝试从input中提取业务编号
if (input) {
  const bizMatch = input.match(/(BIZ\d+|业务编号[：:]\s*([A-Z0-9_]+))/i);
  if (bizMatch) {
    businessId = bizMatch[2] || bizMatch[1];
  }
}

// 上传到 document-ingestor（business_id可以为空）
const uploadResponse = await api.uploadDocument(
  file,
  businessId || '', // 允许为空
  undefined,
  'chat_user'
);
```

### 3. 修改document-ingestor接口 ✅

**文件**: `contract-extraction/services/document-ingestor/main.py`

**修复**:
- 将`business_id`参数改为可选（`Optional[str] = Form(None)`）
- 处理空字符串和None值，统一转换为空字符串
- 更新接口文档说明

**关键代码**:
```python
@app.post("/api/v1/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    business_id: Optional[str] = Form(None),  # 改为可选，允许为空
    ...
):
    # 如果business_id为空字符串或None，转换为None
    business_id = business_id.strip() if business_id else None
    if business_id == '':
        business_id = None
```

### 4. 修改document-ingestor服务层 ✅

**文件**: `contract-extraction/services/document-ingestor/service.py`

**修复**:
- 处理空business_id的情况
- 文件去重逻辑：如果business_id为空，只根据file_hash检查（允许重复上传，因为business_id待定）
- 生成存储路径时使用占位符`PENDING_BIZ`（当business_id为空时）
- 保存到数据库时使用空字符串作为占位符

**关键逻辑**:
```python
# 处理business_id：如果为空或None，使用空字符串作为占位符
final_business_id = business_id if business_id and business_id.strip() else ''

# 文件去重：business_id为空时，允许重复上传
if final_business_id:
    existing_doc = db.query(ContractDocument).filter(
        ContractDocument.file_hash == file_hash,
        ContractDocument.business_id == final_business_id
    ).first()
else:
    # business_id为空时，只根据file_hash检查（允许重复上传，因为business_id待定）
    existing_doc = None
```

### 5. 修改Agent业务编号处理逻辑 ✅

**文件**: `contract-extraction/services/contract-agent/api/routes.py`

**修复**:
- 检测文档是否需要业务编号（`needs_business_id`标记）
- 当文档没有业务编号时，在上下文中添加提示，要求用户提供
- 当用户提供了业务编号且文档需要时，提示Agent更新文档
- 改进业务编号的提取和匹配逻辑

**关键逻辑**:
```python
# 处理业务编号逻辑：
# 1. 如果文档有业务编号且有效（非空），使用文档的业务编号
# 2. 如果文档没有业务编号（空字符串），但用户消息中有业务编号，优先使用用户消息中的
# 3. 如果都没有，保持为空，Agent会在后续对话中要求用户提供

if doc_business_id and doc_business_id.strip():
    # 文档已有业务编号
    if not business_id:
        business_id = doc_business_id
elif business_id:
    # 文档没有业务编号，但用户消息中有，需要在后续更新文档
    logger.info(f"[业务编号] 文档 {file_info.documentId} 暂无业务编号，将从用户消息中获取: {business_id}")
else:
    # 都没有业务编号，标记为需要用户提供
    logger.info(f"[业务编号] 文档 {file_info.documentId} 需要用户提供业务编号")
```

### 6. 更新Agent的backstory ✅

**文件**: `contract-extraction/services/contract-agent/agent.py`

**修复**:
- 在Agent的backstory中添加详细的业务编号处理指导
- 说明文档上传时可能没有业务编号是正常的
- 指导Agent如何友好地要求用户提供业务编号
- 说明业务编号的用途和格式

**关键内容**:
```
📋 **业务编号智能处理：**
- **重要**：文档上传时可能没有业务编号（business_id为空），这是正常的
- **如果文档没有业务编号**：
  - 友好地要求用户提供业务编号（格式：BIZ2024****）
  - 说明业务编号的用途："业务编号用于关联外部系统数据，进行规则校验等操作"
  - 用户可以这样提供："业务编号: BIZ2024001" 或直接说 "BIZ2024001"
```

### 7. 更新前端API接口定义 ✅

**文件**: `contract-extraction/services/chat-frontend/src/services/api.ts`

**修复**:
- 将`uploadDocument`方法的`businessId`参数改为可选
- 允许传递空字符串

## 流程设计

### 场景1：用户上传文件时提供业务编号
1. 用户输入："业务编号: BIZ2024001" 并上传文件
2. 前端从输入中提取业务编号：`BIZ2024001`
3. 文件上传到document-ingestor，附带业务编号
4. Agent收到文档，检测到有业务编号，直接使用

### 场景2：用户上传文件时没有提供业务编号
1. 用户上传文件，但没有提供业务编号
2. 前端传递空字符串给document-ingestor
3. document-ingestor保存文档，business_id为空字符串
4. Agent收到文档，检测到没有业务编号
5. Agent友好地要求用户提供业务编号
6. 用户后续提供业务编号："BIZ2024001"
7. Agent使用该业务编号进行后续操作

### 场景3：用户先上传文件，后提供业务编号
1. 用户上传文件（无业务编号）
2. Agent要求用户提供业务编号
3. 用户回复："业务编号: BIZ2024001"
4. Agent从消息中提取业务编号
5. Agent使用该业务编号处理文档

## 预期效果

1. **会话连续性**：
   - conversation_id正确传递和持久化
   - 刷新页面后仍能保持会话
   - Agent能正确识别同一会话的多次对话

2. **业务编号处理**：
   - 不再自动生成临时业务编号
   - 文档可以没有业务编号上传
   - Agent会友好地要求用户提供业务编号
   - 支持多种业务编号提供方式

3. **用户体验**：
   - 流程更自然，符合用户期望
   - 错误提示更清晰
   - 支持灵活的交互方式

## 注意事项

1. **数据库约束**：
   - 当前数据库schema中`business_id`是`NOT NULL`
   - 使用空字符串`''`作为占位符
   - 如果未来需要真正的NULL值，需要数据库迁移

2. **文件去重**：
   - business_id为空时，允许重复上传（因为business_id待定）
   - 有business_id时，仍然根据file_hash和business_id去重

3. **存储路径**：
   - business_id为空时，使用`PENDING_BIZ`作为占位符
   - 这不会影响文件存储，只是路径的一部分

## 测试建议

1. **ConversationId测试**：
   - 测试多次对话是否使用同一个conversation_id
   - 测试刷新页面后conversation_id是否恢复
   - 测试新对话是否生成新的conversation_id

2. **业务编号测试**：
   - 测试上传文件时不提供业务编号
   - 测试上传文件时提供业务编号
   - 测试后续对话中提供业务编号
   - 测试Agent是否正确要求用户提供业务编号

3. **集成测试**：
   - 测试完整的文件上传→提供业务编号→字段提取→规则校验流程
   - 测试多文档场景下的业务编号处理


