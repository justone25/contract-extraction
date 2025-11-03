# Report Writer Service

报告生成和回写服务，用于生成美观的 JSON、HTML、PDF 格式报告，并支持数据库回写和审计日志记录。

## 功能特性

- ✅ **多格式报告生成**：支持 JSON、HTML、PDF 三种格式
- ✅ **美观精致的报告设计**：现代化的 HTML 报告模板，支持响应式布局
- ✅ **数据库回写**：自动保存报告记录到数据库，支持确认状态管理
- ✅ **审计日志**：完整记录所有操作，支持审计追踪
- ✅ **MCP 协议支持**：通过 MCP 工具接口集成到 Dify Agent

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置

环境变量在 `config/development.env` 中配置。

关键配置：
- `DATABASE_URL`: PostgreSQL 数据库连接字符串
- `MINIO_ENDPOINT`: MinIO 服务地址
- `MINIO_ACCESS_KEY`: MinIO 访问密钥
- `MINIO_SECRET_KEY`: MinIO 密钥
- `MINIO_BUCKET`: 存储桶名称
- `RULE_ENGINE_URL`: Rule Engine 服务地址（默认 http://localhost:8082/api/rule-engine）
- `REPORT_WRITER_PORT`: 服务端口（默认 8004）

## MCP 工具

### 1. generate_report

生成结构化报告（JSON/PDF/HTML）并保存到对象存储。

### 2. save_report_to_db

保存规则执行结果到数据库，记录审计日志。

### 3. get_report

根据 business_id 或 report_id 查询报告信息和下载链接。

## 报告内容

报告包含执行摘要、关键问题分析、规则执行详情、字段提取结果和下一步行动建议。

## 报告模板

HTML 报告模板具有现代化设计、响应式布局、颜色编码和优化的打印样式。

PDF 报告通过 WeasyPrint 从 HTML 转换生成，保持相同的视觉效果。

## 运行

```bash
# 启动服务
./start.sh

# 或使用 Python 直接运行
python main.py
```








