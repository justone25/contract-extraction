# OCR超时问题分析

## 问题描述

1. OCR API调用超时（60秒），但服务仍返回200 OK
2. 前端显示"处理成功"，但详情中没有OCR识别出的Markdown文本
3. status被设置为'uploaded'而不是'failed'或'error'

## 根本原因

### 1. 错误处理逻辑问题（service.py:250-252）

```python
except Exception as e:
    logger.error(f"OCR processing failed: {e}", exc_info=True)
    # OCR 失败不影响文档上传
```

**问题**：
- OCR失败时，只记录日志，不抛出异常
- ocr_confidence和ocr_text保持为None
- status = 'completed' if ocr_confidence else 'uploaded' → 结果是'uploaded'
- 仍然返回200 OK，因为"OCR失败不影响文档上传"

### 2. 前端判断逻辑问题（useChat.ts:232-240）

```typescript
const uploadResponse = await api.uploadDocument(...);
// 只要返回200 OK，就设置为success
const successFileInfo: FileInfo = {
  ...fileInfo,
  uploadStatus: 'success',  // ❌ 没有检查status或content_text
  documentId: uploadResponse.document_id,
  documentInfo: uploadResponse
};
```

**问题**：
- 前端只检查HTTP状态码（200 OK）
- 没有检查响应中的status字段或content_text字段
- 即使OCR失败（status='uploaded', content_text=None），也显示"处理成功"

### 3. 超时时间可能不够

OCR API超时设置为60秒，但对于复杂图片可能不够。

## 解决方案

### 方案1：改进错误处理（推荐）

1. **在响应中包含错误信息**：
   - 添加`error_message`字段到`DocumentUploadResponse`
   - OCR失败时，设置error_message但不抛出异常（保持上传成功）

2. **改进status设置**：
   - OCR失败时，status设为'failed'或'error'
   - 前端可以根据status判断是否真的成功

3. **添加重试机制**：
   - OCR超时时，可以自动重试（可选）

### 方案2：前端改进判断逻辑

1. **检查status字段**：
   - 只有status='completed'才显示"处理成功"
   - status='uploaded'显示"上传成功，处理中..."
   - status='failed'显示"处理失败"

2. **检查content_text**：
   - 如果status='completed'但没有content_text，显示警告

### 方案3：增加超时时间

对于图片OCR，可以增加超时时间到120秒或更长。

## 推荐修复方案

**采用方案1+方案2的组合**：
1. 后端：OCR失败时设置status='failed'，添加error_message字段
2. 前端：检查status和content_text，区分不同状态
3. 可选：增加OCR超时时间到120秒

