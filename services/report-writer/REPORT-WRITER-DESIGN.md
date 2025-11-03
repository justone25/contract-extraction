# Report Writer 实现方案设计

## 核心思路：混合方案（Dify Agent + 轻量级 report-writer）

基于当前流程、规则需求和 Dify 的特性，建议采用**混合方案**：
- **自然语言报告**：直接利用 Dify Agent 的 LLM 能力生成（用于对话展示）
- **结构化报告和数据库操作**：通过轻量级 report-writer MCP 工具实现（JSON/PDF/HTML、数据库回写）

## 方案对比分析

### 方案1：纯 Dify Agent 实现（不推荐）

**优点**：
- 实现简单，无需额外服务
- 可以利用 LLM 的文本生成能力
- 自然语言报告质量高

**缺点**：
- ❌ 无法生成结构化 PDF/HTML 报告（格式复杂）
- ❌ 无法进行数据库回写（审计日志、状态更新）
- ❌ 无法生成标准化的 JSON 报告（格式可能不一致）
- ❌ 难以实现文件存储和下载链接生成

### 方案2：纯代码实现（过度设计）

**优点**：
- 完全控制报告格式
- 可以生成复杂的 PDF/HTML

**缺点**：
- ❌ 无法利用 Dify Agent 的 LLM 能力生成自然语言解释
- ❌ 需要重复实现报告内容生成逻辑
- ❌ 开发工作量大

### 方案3：混合方案（✅ 推荐）

**分工明确**：
- **Dify Agent**：生成自然语言报告（用于对话展示）
- **report-writer MCP 工具**：生成结构化报告、数据库回写、文件存储

**优点**：
- ✅ 充分利用 Dify Agent 的 LLM 能力
- ✅ 结构化报告格式标准化
- ✅ 支持数据库回写和审计日志
- ✅ 支持 PDF/HTML 生成和文件下载
- ✅ 开发工作量适中

## 推荐实现方案

### 1. Dify Agent 负责：自然语言报告生成

**实现方式**：在 Dify Agent Prompt 中明确报告生成要求

**报告内容**：
```
根据规则执行结果，生成可读性报告，包括：

1. **执行摘要**
   - 业务编号：{business_id}
   - 执行时间：{execution_time}
   - 总体结果：共执行 {total_rules} 条规则，通过 {passed_rules} 条，警告 {warning_rules} 条，错误 {error_rules} 条

2. **关键问题分析**
   - 对于 error 级别的规则，详细说明差异原因
   - 引用原文片段和提取的字段值
   - 提供整改建议

3. **规则执行详情**
   - 按规则代码列表，说明每条规则的状态
   - 通过规则：简要说明
   - 警告规则：说明潜在风险
   - 错误规则：详细说明差异和整改建议

4. **字段提取结果**
   - 列出所有提取的字段及其值
   - 标注置信度低的字段，提醒人工确认

5. **下一步行动建议**
   - 需要人工确认的字段列表
   - 需要整改的问题清单
```

**优点**：
- Agent 可以直接调用 `get_rule_results` 获取数据
- 利用 LLM 生成自然流畅的报告
- 用户可以在对话中直接查看

### 2. report-writer MCP 工具负责：结构化报告和数据库操作

#### 2.1 工具1：`generate_report` - 生成结构化报告

**功能**：
- 生成 JSON 格式的结构化报告
- 生成 PDF/HTML 格式的可读性报告
- 保存报告文件到 MinIO 对象存储
- 返回报告下载链接

**输入参数**：
```json
{
  "business_id": "string (必需)",
  "batch_id": "string (可选，如果提供则直接使用，否则从 rule_engine 查询最新结果)",
  "output_formats": ["json", "pdf", "html"],  // 可选，默认 ["json"]
  "save_to_storage": true,  // 是否保存到对象存储
  "template_style": "standard"  // 报告模板风格，可选 "standard", "detailed"
}
```

**输出结果**：
```json
{
  "report_id": "REPORT_20250101_123456",
  "business_id": "BIZ001",
  "batch_id": "BATCH_xxx",
  "report_urls": {
    "json": "https://storage.example.com/reports/REPORT_xxx.json",
    "pdf": "https://storage.example.com/reports/REPORT_xxx.pdf",
    "html": "https://storage.example.com/reports/REPORT_xxx.html"
  },
  "generated_at": "2025-01-01T12:00:00Z",
  "formats": ["json", "pdf", "html"]
}
```

**实现要点**：
- JSON 报告：直接格式化 `get_rule_results` 返回的数据
- PDF 报告：使用 ReportLab 或 WeasyPrint 生成
- HTML 报告：使用 Jinja2 模板生成
- 文件存储：保存到 MinIO，返回公开访问 URL

#### 2.2 工具2：`save_report_to_db` - 数据库回写

**功能**：
- 保存报告记录到数据库（check_reports 表）
- 更新确认状态（confirmation_status）
- 记录审计日志（audit_trails 表）

**输入参数**：
```json
{
  "business_id": "string (必需)",
  "batch_id": "string (必需)",
  "report_id": "string (可选，如果已生成报告)",
  "confirmation_status": "pending_manual_review",  // pending_manual_review, approved_for_writeback, rejected
  "confirmed_by": "string (可选，确认人)",
  "confirmation_notes": "string (可选，确认备注)",
  "field_overrides": {  // 可选，字段人工修正值
    "field_name": "corrected_value"
  }
}
```

**输出结果**：
```json
{
  "success": true,
  "db_record_id": 12345,
  "confirmation_status": "pending_manual_review",
  "saved_at": "2025-01-01T12:00:00Z"
}
```

#### 2.3 工具3：`get_report` - 查询报告

**功能**：
- 根据 business_id 或 report_id 查询报告
- 返回报告元数据和下载链接

**输入参数**：
```json
{
  "business_id": "string (二选一)",
  "report_id": "string (二选一)"
}
```

## 工作流程设计

### 阶段6：结果处理和报告生成（更新后的流程）

**步骤1：Agent 生成自然语言报告（Dify 内置）**
```
Agent 调用 get_rule_results 获取规则执行结果
→ Agent 使用 LLM 生成自然语言报告
→ 在对话中展示给用户
```

**步骤2：生成结构化报告（可选，按需调用）**
```
用户需要下载报告时：
→ Agent 调用 generate_report 工具
→ report-writer 生成 JSON/PDF/HTML 报告
→ 保存到对象存储
→ 返回下载链接给用户
```

**步骤3：数据库回写（自动执行）**
```
规则执行完成后：
→ Agent 调用 save_report_to_db 工具
→ 保存报告记录到数据库
→ 初始化 confirmation_status = "pending_manual_review"
→ 记录审计日志
```

## 实现优先级

### 第一阶段：最小可行方案（MVP）

1. **Dify Agent 自然语言报告**
   - 在 Prompt 中明确报告生成要求
   - Agent 直接生成自然语言报告
   - ✅ 无需额外开发

2. **report-writer 工具1：`save_report_to_db`**
   - 仅实现数据库回写功能
   - 保存报告记录和审计日志
   - ✅ 轻量级实现，快速可用

### 第二阶段：完善功能

3. **report-writer 工具2：`generate_report`**
   - 生成 JSON 格式报告（简单）
   - 生成 HTML 格式报告（中等复杂度）
   - 生成 PDF 格式报告（复杂，可选）

### 第三阶段：高级功能

4. **report-writer 工具3：`get_report`**
   - 查询历史报告
   - 支持报告版本管理

## 代码实现建议

### report-writer 服务结构

```
contract-extraction/services/report-writer/
├── mcp_tools.py          # MCP 工具定义
├── report_generator.py   # 报告生成逻辑
├── db_writer.py          # 数据库回写逻辑
├── templates/            # HTML 报告模板
│   └── report_template.html
├── storage.py            # MinIO 存储集成
└── models.py             # 数据模型
```

### 最小实现示例

**mcp_tools.py**：
```python
class SaveReportToDbTool(MCPToolBase):
    """保存报告到数据库"""
    
    def __init__(self):
        super().__init__(
            name="save_report_to_db",
            description="保存规则执行结果到数据库，记录审计日志"
        )
    
    async def execute(self, arguments: Dict[str, Any]) -> Any:
        business_id = arguments.get("business_id")
        batch_id = arguments.get("batch_id")
        confirmation_status = arguments.get("confirmation_status", "pending_manual_review")
        
        # 1. 从 rule_engine 获取规则执行结果
        # 2. 保存到 check_reports 表
        # 3. 记录审计日志到 audit_trails 表
        # 4. 返回保存结果
```

## 总结

**推荐方案**：混合方案
- **Dify Agent**：生成自然语言报告（对话展示）
- **report-writer MCP 工具**：生成结构化报告（JSON/PDF/HTML）、数据库回写

**开发优先级**：
1. ✅ **立即实现**：Dify Agent 自然语言报告（无需开发）
2. ✅ **优先实现**：`save_report_to_db` 工具（数据库回写）
3. ⏸️ **后续实现**：`generate_report` 工具（结构化报告生成）

**优势**：
- 充分利用 Dify Agent 的 LLM 能力
- report-writer 服务职责单一，易于维护
- 支持渐进式开发，先实现核心功能








