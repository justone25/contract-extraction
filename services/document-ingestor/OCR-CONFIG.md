# DeepSeek OCR 配置说明

## 当前配置：硅基流动 API ✅

本项目使用硅基流动提供的 DeepSeek OCR API 服务。

### 优势

| 特性 | 说明 |
|------|------|
| ✅ 部署难度 | 无需部署，配置即用 |
| ✅ 资源需求 | 无需本地资源 |
| ✅ 响应速度 | 1-3 秒快速响应 |
| ✅ 稳定性 | 云端服务，高可用 |
| ✅ 维护成本 | 零维护成本 |

## 配置详情

### 配置文件

`config/development.env`：
```bash
DEEPSEEK_OCR_URL=https://api.siliconflow.cn/v1
DEEPSEEK_OCR_API_KEY=sk-elvcyfvvvwobgkiusktyrgttojdeknqiawjolzuzuqfloypt
DEEPSEEK_OCR_MODEL=deepseek-ai/DeepSeek-OCR
```

### 测试

```bash
# 快速测试
./quick-test-api.sh

# 详细测试
python test_api_simple.py

# 合同识别测试
python test_contract_ocr.py
```

### API 使用示例

```python
from ocr_client import get_ocr_client

# 自动从环境变量加载配置
client = get_ocr_client()

# 识别文本
result = await client.recognize_text(image_data)
print(result['text'])

# 识别合同
result = await client.recognize_document(image_data, document_type="contract")
print(result['text'])

# 提取特定字段
result = await client.recognize_with_grounding(
    image_data,
    query="提取合同编号、贷款金额、贷款期限"
)
print(result['text'])
```

## 性能指标

- **响应时间**: 1-3 秒
- **识别准确率**: 95%+
- **并发能力**: 高（云端处理）
- **稳定性**: 99.9%+

## 使用建议

### 适用场景

✅ **推荐使用硅基流动 API**
- 快速开发和测试
- 中小规模文档处理
- 无需本地部署维护
- 需要稳定可靠的服务

### 注意事项

- API 按使用量计费，注意成本控制
- 文档数据会上传到云端，注意数据安全
- 网络连接质量影响响应速度

## 故障排查

### API 连接问题

```bash
# 测试 API 连接
curl https://api.siliconflow.cn/v1/models \
  -H "Authorization: Bearer $DEEPSEEK_OCR_API_KEY"
```

### 环境变量问题

```bash
# 检查环境变量
echo $DEEPSEEK_OCR_API_KEY
echo $DEEPSEEK_OCR_URL

# 重新加载环境变量
source ../../config/development.env
```

### 依赖问题

```bash
# 检查依赖
python -c "import httpx, PIL; print('OK')"

# 重新安装依赖
pip install -r requirements.txt
```

## 参考资料

- [硅基流动官网](https://siliconflow.cn/)
- [DeepSeek OCR 文档](https://github.com/deepseek-ai/DeepSeek-OCR)
- [API 设置完成文档](./API-SETUP-COMPLETE.md)
