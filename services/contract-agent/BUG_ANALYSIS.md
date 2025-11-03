# Bug 分析报告：Session 断开和文件信息识别问题

## 问题 1：Session 断开问题

### 现象

在同一个 session 内的对话，agent 将其当做了两个 session 处理。从日志可以看到：

- 第一个请求：`conversation_id=c085cd7f-a262-4755-97b4-0bb9a6e9a3df`
- 第二个请求：`conversation_id=aea1cf7c-a278-4db0-94e8-bbf4646b74f8`

两个请求的对话上下文都显示："📋 **对话上下文**：这是新的对话，用户刚刚开始使用系统。"

### 根本原因

**前端在发送消息时没有传递`conversation_id`给后端**

1. **前端代码问题** (`contract-extraction/services/chat-frontend/src/services/api.ts:44-56`)：

   ```typescript
   async sendMessage(
     message: string,
     files?: FileInfo[]
   ): Promise<ChatResponse> {
     // ❌ 没有接收 conversation_id 参数
     const response = await fetch(`${this.baseURL}/api/chat`, {
       method: 'POST',
       headers: {
         'Content-Type': 'application/json',
       },
       body: JSON.stringify({
         message,
         files,
         // ❌ 没有传递 conversation_id
       }),
     });
   }
   ```

2. **前端 Hook 问题** (`contract-extraction/services/chat-frontend/src/hooks/useChat.ts:170`)：

   ```typescript
   const response = await api.sendMessage(messageContent, messageFilesToSend);
   // ✅ 虽然保存了 conversation_id
   setCurrentConversationId(response.conversation_id);
   // ❌ 但下次发送消息时没有使用它
   ```

3. **后端逻辑** (`contract-extraction/services/contract-agent/api/routes.py:127`)：
   ```python
   conversation_id = request.conversation_id or str(uuid.uuid4())
   # 如果前端没有传 conversation_id，就会生成新的UUID
   ```

### 修复方案

1. 修改前端`api.ts`的`sendMessage`方法，接收并传递`conversation_id`参数
2. 修改前端`useChat.ts`的`sendMessage`方法，传递当前保存的`currentConversationId`

---

## 问题 2：文件信息识别问题

### 现象

用户第一句对话是在文件被 document-ingestor 处理成功后，跟随业务编号发送的。但 agent 的反馈似乎认为这句话不包含图片信息。

从日志分析：

- 第 18 行：`[文件处理] 文件已上传: 附件1-2借款凭证.jpg -> DOC202511030858457E3BDDFE, 业务编号: TEMP_1762131525853`
- 第 70 行：agent 的上下文显示文件状态为"处理中"：`⏸ 附件1-2借款凭证.jpg (文档ID: DOC202511030858457E3BDDFE, 业务编号: TEMP_1762131525853, 状态: 处理中)`

### 根本原因

**文件处理完成的判断逻辑有缺陷**

1. **判断逻辑问题** (`contract-extraction/services/contract-agent/api/routes.py:412-413`)：

   ```python
   processed_docs = [d for d in uploaded_documents if d.get("status") == "completed" and d.get("ocr_confidence")]
   unprocessed_docs = [d for d in uploaded_documents if d.get("status") != "completed" or not d.get("ocr_confidence")]
   ```

   这个逻辑要求**同时满足**两个条件：

   - `status == "completed"`
   - `ocr_confidence` 存在

2. **文档信息传递问题** (`contract-extraction/services/contract-agent/api/routes.py:338-339`)：

   ```python
   uploaded_documents.append({
       "document_id": file_info.documentId,
       "business_id": doc_business_id or business_id or "",
       "filename": file_info.name,
       "status": document_info.get("status", "completed"),  # 默认"completed"
       "ocr_confidence": document_info.get("ocr_confidence")  # 可能为None
   })
   ```

   如果`documentInfo`中没有`ocr_confidence`字段，即使`status`是"completed"，文件也会被归类为"未处理"。

3. **前端上传响应可能缺少字段**：
   - 前端上传文件后，`document-ingestor`返回的响应可能不包含`ocr_confidence`字段
   - 或者字段名不匹配（如使用`confidence`而不是`ocr_confidence`）

### 根本原因确认

**`DocumentUploadResponse`模型不包含`ocr_confidence`字段**

通过代码检查发现：

- `contract-extraction/services/document-ingestor/models.py:16-26`：`DocumentUploadResponse`模型**不包含**`ocr_confidence`字段
- `contract-extraction/services/document-ingestor/models.py:32-44`：`DocumentInfo`模型**包含**`ocr_confidence`字段
- `contract-extraction/services/document-ingestor/service.py:295`：返回的是`DocumentUploadResponse`，所以不包含`ocr_confidence`

这意味着：

1. 前端上传文件后，收到的响应不包含`ocr_confidence`
2. 前端将这个响应保存到`fileInfo.documentInfo`中
3. 后端在判断文件是否处理完成时（第 412 行），需要`ocr_confidence`字段，但这个字段不存在
4. 因此文件即使`status`是"completed"，也会被归类为"未处理"

### 修复方案

#### 方案 1：修改`DocumentUploadResponse`模型（推荐）

在`DocumentUploadResponse`中添加`ocr_confidence`字段，并在返回时包含该字段。

#### 方案 2：改进后端判断逻辑（临时方案）

修改后端的判断逻辑，即使没有`ocr_confidence`，只要`status`是"completed"也应该认为是已处理。

#### 方案 3：查询文档详情接口（备选方案）

后端在收到文件信息后，如果缺少`ocr_confidence`，查询文档详情接口获取完整的文档信息。

**推荐采用方案 1+方案 2 的组合**：

- 方案 1 解决根本问题，确保响应包含完整信息
- 方案 2 作为容错机制，即使响应格式不完整也能正确判断

---

## 代码位置总结

### 需要修改的文件

1. **前端**：

   - `contract-extraction/services/chat-frontend/src/services/api.ts` - 添加`conversation_id`参数
   - `contract-extraction/services/chat-frontend/src/hooks/useChat.ts` - 传递`conversation_id`

2. **后端**：
   - `contract-extraction/services/contract-agent/api/routes.py` - 改进文件处理完成判断逻辑
   - 可能需要检查`document-ingestor`的响应格式
