# Document Ingestor Service

文档入库与OCR处理服务

## 功能

- ✅ 文件上传（支持 PDF、Word、图片）
- ✅ MinIO 文件存储
- ✅ 文件哈希计算
- ✅ 文件去重检查
- ✅ 合同类型自动识别
- ✅ 数据库记录管理
- ✅ 审计日志记录
- ✅ OCR 处理（DeepSeek OCR 集成）
- ✅ 图像预处理（去噪、倾斜校正、对比度增强）
- ⬜ 版式解析（待实现）

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置

环境变量在 `config/development.env` 中配置。

关键配置：
- `MINIO_ENDPOINT`: MinIO 服务地址
- `MINIO_ACCESS_KEY`: MinIO 访问密钥
- `MINIO_SECRET_KEY`: MinIO 密钥
- `MINIO_BUCKET`: 存储桶名称
- `DATABASE_URL`: 数据库连接字符串
- `DEEPSEEK_OCR_URL`: DeepSeek OCR 服务地址（默认 http://localhost:8000/v1）

## DeepSeek OCR 服务

本服务使用 **硅基流动 API** 提供 OCR 功能。

### 配置

在 `config/development.env` 中已配置：
```bash
DEEPSEEK_OCR_URL=https://api.siliconflow.cn/v1
DEEPSEEK_OCR_API_KEY=sk-elvcyfvvvwobgkiusktyrgttojdeknqiawjolzuzuqfloypt
DEEPSEEK_OCR_MODEL=deepseek-ai/DeepSeek-OCR
```

### 优势

- ✅ **无需本地部署** - 不需要下载大模型
- ✅ **响应速度快** - 1-3 秒完成识别
- ✅ **无资源要求** - 不需要大量内存
- ✅ **稳定可靠** - 云端服务，高可用
- ✅ **即开即用** - 配置简单，立即可用

### OCR 功能

- **文本识别**: 自动识别文档中的所有文本
- **图像预处理**: 去噪、倾斜校正、对比度增强
- **PDF 处理**: 自动将 PDF 转换为图像并逐页识别
- **置信度评估**: 评估 OCR 结果的可信度
- **Grounding 模式**: 提取特定字段信息

### 测试 OCR

```bash
# 快速测试 API
./quick-test-api.sh

# 或手动测试
python test_api_simple.py

# 测试合同识别
python test_contract_ocr.py
```

详见 [API-SETUP-COMPLETE.md](./API-SETUP-COMPLETE.md) 和 [OCR-CONFIG.md](./OCR-CONFIG.md)

## 运行

```bash
# 确保基础设施已启动
cd ../../
./scripts/start-dev.sh

# 运行服务
python main.py
```

服务将在 `http://localhost:8001` 启动。

## API 文档

启动服务后访问：
- Swagger UI: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc

## API 端点

### 1. 上传单个文档

```bash
POST /api/v1/upload

# 示例
curl -X POST "http://localhost:8001/api/v1/upload" \
  -F "file=@contract.pdf" \
  -F "business_id=BIZ20241029001" \
  -F "contract_type=loan_contract" \
  -F "upload_user=user123"
```

### 2. 批量上传文档

```bash
POST /api/v1/upload-batch

# 示例
curl -X POST "http://localhost:8001/api/v1/upload-batch" \
  -F "files=@contract1.pdf" \
  -F "files=@contract2.pdf" \
  -F "business_id=BIZ20241029001" \
  -F "upload_user=user123"
```

### 3. 获取文档信息

```bash
GET /api/v1/document/{document_id}

# 示例
curl "http://localhost:8001/api/v1/document/DOC20241029001ABC123"
```

### 4. 获取业务的所有文档

```bash
GET /api/v1/documents/business/{business_id}

# 示例
curl "http://localhost:8001/api/v1/documents/business/BIZ20241029001"
```

## 支持的文件类型

- PDF: `.pdf`
- Word: `.doc`, `.docx`
- 图片: `.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`, `.bmp`

## 合同类型自动识别

系统会根据文件名自动识别合同类型：

- `loan_contract`: 借款合同
- `guarantee_contract`: 担保合同
- `mortgage_contract`: 抵押合同
- `pledge_contract`: 质押合同
- `financing_contract`: 融资合同
- `loan_voucher`: 借款凭证
- `withdrawal_application`: 提款申请书
- `resolution`: 决议
- `credit_approval`: 授信批复
- `unknown`: 未知类型

## 文件去重

系统会自动计算文件的 SHA256 哈希值，如果相同业务编号下已存在相同哈希的文件，将返回已存在的文档信息，不会重复上传。

## 存储结构

文件在 MinIO 中的存储路径：
```
{bucket}/{YYYY}/{MM}/{DD}/{business_id}/{document_id}.{ext}
```

示例：
```
contracts/2024/10/29/BIZ20241029001/DOC20241029001ABC123.pdf
```

## 数据库记录

上传的文档会在 `contract_documents` 表中创建记录，包含：
- 文档 ID
- 业务编号
- 合同类型
- 文件路径
- 文件哈希
- 上传时间
- 上传用户
- 状态

同时会在 `audit_trails` 表中记录审计日志。

## 错误处理

- 不支持的文件类型：返回 400 错误
- 文件上传失败：返回 500 错误
- 数据库错误：自动回滚事务

## 测试

### 测试 OCR 功能

```bash
# 快速测试 API
./quick-test-api.sh

# 测试合同识别
python test_contract_ocr.py
```

### 测试文件上传

```bash
# 测试上传功能
python test_upload.py
```

## 下一步

- [x] 集成 DeepSeek OCR 引擎
- [x] 实现图像预处理
- [ ] 实现版式解析和章节识别
- [ ] 实现合同类型智能识别（基于 OCR 内容）
- [ ] 实现 MCP 工具接口
