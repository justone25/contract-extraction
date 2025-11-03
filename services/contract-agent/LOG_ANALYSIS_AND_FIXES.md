# Agent日志分析和修复总结

## 分析日期
2025-11-03

## 日志文件
`/tmp/contract-agent.log`

## 发现的问题

### 1. document_query工具参数验证失败 ✅ 已修复

**问题描述**：
- Agent调用`document_query`时，传入了`{'document_id': 'DOC20251103104425A36D0403', 'business_id': None}`
- 工具包装器验证失败：`参数 'business_id' 验证失败：Input should be a valid string`
- 同样的问题也出现在只传`business_id`时，`document_id`为None也会失败

**根本原因**：
- 工具包装器在创建Pydantic模型时，对于可选字段（不在required列表中），使用了`str`类型而不是`Optional[str]`
- 当CrewAI/LangChain传递None值时，Pydantic验证失败
- 即使字段不在required列表中，Pydantic仍然会验证类型，不允许str类型接受None值

**修复方案**：
1. 修改`_create_field_from_schema()`函数，对于可选字段使用`Optional[python_type]`
2. 在验证前过滤掉None值，避免传递None给Pydantic
3. 在调用MCP工具前再次过滤None值（双重保险）

**修复文件**：
- `contract-extraction/services/contract-agent/mcp/tool_wrapper.py`

**关键修改**：
```python
# 如果字段不是必需的，使用Optional类型允许None值
if prop_name not in required:
    python_type = Optional[python_type]

# 预处理：过滤掉None值（CrewAI可能会传递None作为可选参数）
filtered_kwargs = {k: v for k, v in kwargs.items() if v is not None}
validated_args = ArgsSchema(**filtered_kwargs)
validated_kwargs = validated_args.model_dump(exclude_none=True)
```

### 2. field_extract工具调用缺少必需参数 ⚠️ 部分修复

**问题描述**：
- Agent调用`field_extract`时只传了`document_id`和`save_to_db`
- 缺少必需的`contract_text`和`fields`参数
- 错误：`Field required [type=missing, input_value={'document_id': 'DOC20251...1290', 'metadata': {}}}]`

**根本原因**：
- Agent没有先调用`document_query`获取文档内容（`content_text`）
- 即使Agent调用了`document_query`，如果该工具失败，也无法获取`contract_text`
- `document_query`工具返回的`DocumentInfo`模型缺少`content_text`字段

**修复方案**：
1. ✅ 修复`document_query`工具的参数验证问题（已完成）
2. ✅ 在`DocumentInfo`模型中添加`content_text`字段（已完成）
3. ⚠️ 改进Agent的backstory，明确指导工具调用顺序

**修复文件**：
- `contract-extraction/services/document-ingestor/models.py` - 添加`content_text`字段

### 3. report-writer服务不可用 ⚠️ 非致命问题

**问题描述**：
- `report-writer`服务返回502错误
- 工具发现时失败，但不影响其他工具的使用

**影响**：
- 非致命问题，不影响核心功能
- Agent可以继续使用其他工具

**建议**：
- 检查`report-writer`服务是否正常运行
- 或者从工具发现列表中暂时移除该服务

### 4. Agent工具调用重试次数过多 ⚠️ 已通过max_iterations限制

**问题描述**：
- `document_query`失败了8次，`field_extract`失败了3次
- 说明Agent在遇到错误时会多次重试

**缓解措施**：
- 已通过`max_iterations=15`限制最大迭代次数
- 这可以防止无限重试

## 其他发现

### 工具调用流程问题

从日志可以看出Agent的正确工具调用流程应该是：
1. `document_query` - 获取文档信息（包括`content_text`）
2. `get_fields_by_rules` - 根据文档类型获取需要提取的字段列表
3. `field_extract` - 使用`contract_text`和`fields`提取字段
4. `run_rules` - 执行规则校验

但Agent没有按照这个顺序执行，导致工具调用失败。

## 修复内容总结

### 已修复 ✅

1. **工具包装器Optional类型支持**
   - 可选字段现在使用`Optional[str]`类型
   - 嵌套字段也支持Optional类型

2. **None值过滤**
   - 在验证前过滤None值
   - 在调用MCP工具前再次过滤None值

3. **DocumentInfo模型完善**
   - 添加`content_text`字段，使Agent可以获取文档内容

### 需要改进 ⚠️

1. **Agent工具调用指导**
   - 需要在Agent的backstory中更明确地说明工具调用顺序
   - 指导Agent先调用`document_query`获取`content_text`，再调用`field_extract`

2. **错误处理改进**
   - 当工具调用失败时，提供更清晰的错误信息和解决建议
   - 避免Agent盲目重试

## 测试建议

1. **测试document_query工具**：
   - 只传`document_id`
   - 只传`business_id`
   - 验证返回结果包含`content_text`

2. **测试field_extract工具**：
   - 先调用`document_query`获取`content_text`
   - 再调用`field_extract`，传入`contract_text`和`fields`

3. **测试完整流程**：
   - 上传文档 → 查询文档 → 提取字段 → 执行规则校验


