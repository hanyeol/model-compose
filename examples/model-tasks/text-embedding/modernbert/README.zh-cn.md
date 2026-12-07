# ModernBERT 文本嵌入示例

本示例使用 Answer.AI 的 ModernBERT base 模型在本地生成文本嵌入。ModernBERT 是一个经过现代化改造的 BERT 架构，加入了 Rotary 位置嵌入、GeGLU 激活和 8K 上下文窗口，可作为嵌入与分类任务的强大主干。

## 前置条件

- 已安装 model-compose 并可在 PATH 中使用
- 运行嵌入模型所需的系统资源（建议 4GB 以上内存）
- 首次下载模型所需的网络连接

## 运行方式

1. 启动服务：
   ```bash
   model-compose up
   ```

2. 运行工作流：

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入参数
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## 组件详情

- **系列**：ModernBERT（Answer.AI）
- **仓库**：[answerdotai/ModernBERT-base](https://huggingface.co/answerdotai/ModernBERT-base)
- **输出维度**：768
- **最大序列长度**：8,192 tokens
- **语言**：英文
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

ModernBERT-base 只是一个预训练主干，并非专为检索做过微调的嵌入模型。均值池化后的向量可用于通用语义相似度；如需最佳检索质量，建议使用社区在 ModernBERT 基础上针对检索微调的嵌入检查点（Hub 上有多个变体可选）。

## 故障排除

- **内存不足**：减少输入长度，或保持 `max_concurrent_count: 1`（此处已为默认值）。
- **首次请求较慢**：首次下载模型（约 550MB）和加载需一分钟左右。
- **检索质量低于预期**：切换到针对检索做过微调的 ModernBERT 嵌入检查点。
