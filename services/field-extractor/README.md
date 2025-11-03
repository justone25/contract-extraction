# Field Extractor Service

字段提取服务 - 从合同文档中提取关键字段

## 功能模块

### 1. 模板匹配 (`template_matcher.py`)
- 基于正则表达式的字段提取
- 章节锚点定位
- Key-Value 偏移定位
- 适用于标准化合同

### 2. 数值标准化 (`value_normalizer.py`)
- 中文金额转换（壹佰万元 -> 1000000.00）
- 单位处理（万元、亿元转换）
- 日期格式标准化（ISO 8601）
- 利率格式转换（百分号转小数）

### 3. LLM 提取 (`llm_extractor.py`)
- 使用 Qwen3-32B 进行智能提取
- 提示词模板管理
- 分段提问策略
- 提取结果验证

### 4. 向量检索 (`vector_store.py`, `embeddings.py`, `semantic_retriever.py`)
- Milvus 向量数据库集成
- BAAI/bge-large-zh-v1.5 embedding 模型
- 语义检索功能
- 相似章节查找

## 快速开始

### 1. 设置环境

```bash
# 创建虚拟环境（首次）
./setup-venv.sh

# 激活虚拟环境（每次使用）
source venv/bin/activate

# 或使用快捷方式
source activate.sh
```

### 2. 配置环境变量

```bash
# 加载配置
export $(cat ../../config/development.env | grep -v '^#' | xargs)
```

### 3. 运行测试

```bash
# 测试模板匹配
python test_template_matcher.py

# 测试数值标准化
python test_value_normalizer.py

# 测试字段提取主流程（推荐）
python test_field_extraction_simple.py
```

## 使用示例

### 模板匹配

```python
from template_matcher import TemplateMatcher

matcher = TemplateMatcher()

# 提取金额
result = matcher.extract_field(
    field_name="loan_amount",
    text="贷款金额为人民币壹佰万元整（¥1,000,000.00）",
    patterns=["贷款金额.*?([\\d,]+\\.?\\d*)"]
)

print(result.value)  # "1,000,000.00"
```

### 数值标准化

```python
from value_normalizer import ValueNormalizer

normalizer = ValueNormalizer()

# 中文金额转换
amount = normalizer.normalize_chinese_amount("壹佰万元整")
print(amount)  # 1000000.0

# 日期标准化
date = normalizer.normalize_date("2024年1月1日")
print(date)  # "2024-01-01"
```

### LLM 提取

```python
from llm_extractor import LLMExtractor

extractor = LLMExtractor()

# 提取字段
result = await extractor.extract_single_field(
    field_name="loan_amount",
    field_description="贷款金额，包括中文大写和数字金额",
    field_type="amount",
    contract_text=contract_text
)

print(f"值: {result.value}")
print(f"置信度: {result.confidence}")
print(f"推理: {result.reasoning}")
```

### 语义检索

```python
from semantic_retriever import SemanticRetriever

retriever = SemanticRetriever()

# 索引文档
await retriever.index_document(
    document_id="DOC001",
    sections=sections
)

# 语义检索
results = await retriever.search_by_text(
    query_text="贷款金额是多少",
    top_k=3
)

for result in results:
    print(f"相似度: {result.score:.4f}")
    print(f"内容: {result.content}")
```

## 依赖服务

### 必需
- **硅基流动 API**: LLM 和 Embedding
  - 环境变量: `DEEPSEEK_OCR_API_KEY`
  - 用于: Qwen3-32B LLM 和 BAAI/bge-large-zh-v1.5 Embedding

### 可选
- **Milvus**: 向量数据库（用于语义检索）
  - 环境变量: `MILVUS_HOST`, `MILVUS_PORT`
  - 启动: `docker-compose up -d milvus-standalone`

- **PostgreSQL**: 关系数据库（用于存储提取结果）
  - 环境变量: `DATABASE_URL`
  - 启动: `docker-compose up -d postgres`

## 项目结构

```
field-extractor/
├── venv/                          # 虚拟环境（不提交）
├── template_matcher.py            # 模板匹配引擎
├── value_normalizer.py            # 数值标准化
├── llm_extractor.py               # LLM 提取
├── vector_store.py                # Milvus 向量存储
├── embeddings.py                  # 文本向量化
├── semantic_retriever.py          # 语义检索
├── test_*.py                      # 测试脚本
├── setup-venv.sh                  # 环境设置脚本
├── activate.sh                    # 快速激活脚本
├── requirements.txt               # 依赖列表
└── README.md                      # 本文档
```

## 开发指南

### 添加新的提取模式

1. 在 `template_matcher.py` 中添加正则模式
2. 在 `value_normalizer.py` 中添加标准化逻辑
3. 编写测试用例
4. 更新文档

### 添加新的 LLM 提示词

1. 在 `llm_extractor.py` 的 `PromptTemplate` 类中添加模板
2. 测试提示词效果
3. 调整温度和 max_tokens 参数

### 优化向量检索

1. 调整 Milvus 索引参数（`nlist`, `nprobe`）
2. 尝试不同的 embedding 模型
3. 调整相似度阈值

## 性能指标

| 模块 | 性能 |
|------|------|
| 模板匹配 | <50ms |
| 数值标准化 | <10ms |
| LLM 提取 | 2-5秒 |
| Embedding | ~0.5秒/文本 |
| 向量检索 | <100ms |

## 故障排查

### 虚拟环境问题

```bash
# 删除并重新创建
rm -rf venv
./setup-venv.sh
```

### API Key 错误

```bash
# 检查环境变量
echo $DEEPSEEK_OCR_API_KEY

# 重新加载配置
export $(cat ../../config/development.env | grep -v '^#' | xargs)
```

### Milvus 连接失败

```bash
# 检查 Milvus 是否运行
docker ps | grep milvus

# 启动 Milvus
cd ../..
docker-compose up -d milvus-standalone

# 查看日志
docker-compose logs milvus-standalone
```

## 相关文档

- [Python 环境设置指南](../../docs/PYTHON-ENV-SETUP.md)
- [任务 3.1 总结](../../docs/TASK-3.1-SUMMARY.md) - 模板匹配
- [任务 3.2 总结](../../docs/TASK-3.2-SUMMARY.md) - 数值标准化
- [任务 3.3 总结](../../docs/TASK-3.3-SUMMARY.md) - LLM 提取
- [任务 3.4 总结](../../docs/TASK-3.4-SUMMARY.md) - 向量检索

## 许可证

内部项目
