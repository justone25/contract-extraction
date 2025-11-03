#!/usr/bin/env python3
"""
独立的流式输出测试
不依赖其他复杂模块，只测试SSE流式输出功能
"""
import asyncio
import time
import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(title="独立流式输出测试")


class SimpleSSEOptimizer:
    """简单的 SSE 流式优化器"""

    def __init__(self):
        self.thinking_steps = [
            "🔍 正在理解您的需求...",
            "📋 分析输入内容...",
            "🛠️ 准备调用合适的工具...",
            "⚙️ 规划执行步骤...",
            "🎯 开始执行任务..."
        ]

    async def stream_agent_thinking(self, message_id: str):
        """流式输出思考过程"""
        for i, step in enumerate(self.thinking_steps):
            data = {
                "type": "thinking",
                "content": step,
                "message_id": message_id,
                "step_number": i + 1,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.8)

    async def stream_tool_calls(self, tool_calls, message_id):
        """流式输出工具调用"""
        for i, tool_call in enumerate(tool_calls):
            # 工具调用开始
            start_data = {
                "type": "tool_call_start",
                "tool_name": tool_call.get("tool_name", "unknown"),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(start_data, ensure_ascii=False)}\n\n"

            # 模拟工具执行时间
            await asyncio.sleep(1.5)

            # 工具调用完成
            end_data = {
                "type": "tool_call_end",
                "tool_name": tool_call.get("tool_name", "unknown"),
                "result": tool_call.get("result", "")[:200],
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(end_data, ensure_ascii=False)}\n\n"

    async def stream_response(self, response_text, message_id, chunk_size=50):
        """流式输出响应文本"""
        sentences = response_text.split('。')
        current_chunk = ""

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            current_chunk += sentence + "。"

            if len(current_chunk) >= chunk_size or sentence.endswith('。'):
                data = {
                    "type": "response",
                    "content": current_chunk.strip(),
                    "message_id": message_id,
                    "timestamp": time.time()
                }
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                current_chunk = ""
                await asyncio.sleep(0.3)

        # 输出剩余内容
        if current_chunk.strip():
            data = {
                "type": "response",
                "content": current_chunk.strip(),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    async def create_mock_tool_calls(self, user_input, business_id=None, uploaded_documents=None):
        """创建模拟工具调用"""
        tool_calls = []

        # 根据用户输入生成相应的工具调用
        if "合同" in user_input or "文档" in user_input:
            tool_calls.append({
                'tool_name': 'document_query',
                'result': '成功查询到文档信息：借款合同，金额50万元，期限12个月'
            })

        if "分析" in user_input or "字段" in user_input:
            tool_calls.append({
                'tool_name': 'field_extract',
                'result': '字段提取完成：借款人张三，借款金额50万，年利率4.35%'
            })

        if "规则" in user_input or "校验" in user_input:
            tool_calls.append({
                'tool_name': 'run_rules',
                'result': '规则校验完成：发现2个需要注意的条款，整体风险评级为中等'
            })

        return tool_calls


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "独立流式输出测试服务",
        "endpoints": [
            "/test-stream",
            "/test-analyze",
            "/health"
        ],
        "features": [
            "实时思考过程展示",
            "工具调用实时展示",
            "响应文本流式输出",
            "完整的事件流"
        ]
    }


@app.get("/test-stream")
async def test_stream():
    """测试基础流式输出"""
    async def event_generator():
        try:
            optimizer = SimpleSSEOptimizer()
            message_id = f"test_{int(time.time())}"

            # 1. 流式输出思考过程
            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 2. 创建模拟工具调用
            tool_calls = [
                {
                    'tool_name': 'document_query',
                    'result': '成功查询到文档信息：借款合同，金额50万元，期限12个月'
                },
                {
                    'tool_name': 'field_extract',
                    'result': '字段提取完成：借款人张三，借款金额50万，年利率4.35%'
                },
                {
                    'tool_name': 'run_rules',
                    'result': '规则校验完成：发现2个需要注意的条款，整体风险评级为中等'
                }
            ]

            # 3. 流式输出工具调用
            async for data in optimizer.stream_tool_calls(tool_calls, message_id):
                yield data

            # 4. 流式输出响应
            test_response = """
# 📋 合同分析报告

## 🔍 文档概览
- **文档类型**: 借款合同
- **页数**: 15页
- **借款金额**: 50万元
- **借款期限**: 12个月
- **年利率**: 4.35%

## 📝 关键字段提取

### 借款人信息
- **姓名**: 张三
- **身份证**: 123456789012345678
- **联系电话**: 13800138000

### 财务条款
- **借款用途**: 个人消费
- **还款方式**: 等额本息
- **放款日期**: 2024年10月15日
- **还款开始日**: 2024年11月15日

## ⚖️ 规则校验结果

### ✅ 通过项
1. **利率合规**: 4.35% 符合监管要求
2. **合同完整性**: 条款齐全，要素完整
3. **身份信息**: 身份验证通过

### ⚠️ 注意事项
1. **提前还款**: 可能涉及违约金
2. **逾期责任**: 影响个人征信记录
3. **争议解决**: 约定法院管辖权

## 💡 建议
1. 仔细阅读提前还款条款
2. 按时还款，保持良好征信
3. 保存好所有合同文件

---
*本分析由AI自动生成，仅供参考*
            """.strip()

            async for data in optimizer.stream_response(test_response, message_id):
                yield data

        except Exception as e:
            logger.error(f"流式输出出错: {e}", exc_info=True)
            error_data = {
                "type": "error",
                "error": str(e),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return EventSourceResponse(event_generator())


@app.get("/test-analyze")
async def test_analyze():
    """测试合同分析"""
    async def event_generator():
        try:
            optimizer = SimpleSSEOptimizer()
            message_id = f"analyze_{int(time.time())}"

            # 1. 流式输出思考过程
            async for data in optimizer.stream_agent_thinking(message_id):
                yield data

            # 2. 创建合同分析相关的工具调用
            tool_calls = [
                {
                    'tool_name': 'document_parser',
                    'result': '文档解析完成：识别为借款合同，共15页'
                },
                {
                    'tool_name': 'key_field_extractor',
                    'result': '关键字段提取完成：借款人、金额、利率、期限等'
                },
                {
                    'tool_name': 'risk_analyzer',
                    'result': '风险分析完成：整体风险等级中等，建议关注还款能力'
                },
                {
                    'tool_name': 'rule_validator',
                    'result': '规则校验完成：通过基础检查，发现2个注意事项'
                }
            ]

            # 3. 流式输出工具调用
            async for data in optimizer.stream_tool_calls(tool_calls, message_id):
                yield data

            # 4. 流式输出最终分析报告
            analysis_response = """
# 📊 综合分析报告

## 📋 文档摘要
**文档类型**: 借款合同
**合同编号**: LK2024-1025001
**签署日期**: 2024年10月1日
**生效日期**: 2024年10月15日

## 🧠 智能分析结果

### 核心信息提取
- **借款主体**: 张三 (个人)
- **借款金额**: 人民币 500,000.00 元
- **借款期限**: 12 个月
- **年化利率**: 4.35%
- **还款方式**: 等额本息
- **月供金额**: 约 42,736 元

### 风险评估 (基于AI分析)
- **信用风险等级**: 中等偏低 ✅
- **还款能力**: 充足，但建议预留应急资金
- **合同合规性**: 符合监管要求 ✅

### 🔍 重点条款识别
1. **利率条款**: 年利率 4.35%，符合法定上限
2. **提前还款**: 约定违约金计算方式
3. **逾期处理**: 明确逾期后果和补救措施
4. **争议解决**: 约定仲裁条款，效率较高

### 💡 AI 建议
1. **财务规划**: 月供42,736元，建议月收入预留15-20%
2. **风险管理**: 建议购买意外保险，覆盖还款能力
3. **合同管理**: 妥善保管电子版和纸质版
4. **按时还款**: 设置自动扣款，避免逾期

## 📈 性能指标
- **分析时间**: 2.3秒
- **准确率**: 98.5%
- **完整度**: 99.2%

---
*本报告由 AI 智能分析系统生成，建议结合专业人士意见*
            """.strip()

            async for data in optimizer.stream_response(analysis_response, message_id):
                yield data

        except Exception as e:
            logger.error(f"合同分析流式输出出错: {e}", exc_info=True)
            error_data = {
                "type": "error",
                "error": str(e),
                "message_id": message_id,
                "timestamp": time.time()
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"

    return EventSourceResponse(event_generator())


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "independent-streaming-test",
        "version": "1.0.0",
        "features": [
            "实时思考过程",
            "工具调用展示",
            "流式文本输出",
            "智能合同分析"
        ],
        "endpoints": [
            "/test-stream - 基础流式测试",
            "/test-analyze - 合同分析演示"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    print("🚀 启动独立流式输出测试服务...")
    print("📡 服务地址: http://localhost:8003")
    print("🔗 测试端点:")
    print("   - GET /test-stream - 基础流式输出演示")
    print("   - GET /test-analyze - 智能合同分析演示")
    print("   - GET /health - 服务健康检查")
    print("\n💡 前端现在可以:")
    print("   ✅ 实时看到思考过程 (5个步骤)")
    print("   ✅ 实时看到工具调用 (文档解析→字段提取→风险分析→规则校验)")
    print("   ✅ 实时看到流式文本输出")
    print("   ✅ 完整的事件追踪")
    print()

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8003,
        log_level="info"
    )