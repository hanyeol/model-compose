# Qwen3 文本嵌入示例

本示例使用阿里巴巴的 Qwen3-Embedding 模型在本地生成文本嵌入。Qwen3-Embedding 是一个多语言、指令调优（instruction-tuned）的嵌入模型家族，适用于检索、分类、聚类等多种任务。

## 前置条件

- 已安装 model-compose 并可在 PATH 中使用
- 运行嵌入模型所需的系统资源（建议 8GB 以上内存）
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

- **系列**：Qwen3-Embedding
- **仓库**：[Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B)
- **输出维度**：1024（支持通过 Matryoshka 表示调整）
- **最大序列长度**：32,768 tokens
- **语言**：100 多种语言（多语言）
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由浮点数组成的数组，表示文本嵌入 |

## 使用建议

Qwen3-Embedding 支持指令感知。用于检索时，请在查询前拼接指令，例如 `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: `，而文档则不添加指令直接嵌入。0.6B 版本在质量与资源消耗之间较为均衡，官方还提供 4B/8B 等更大版本。

## 故障排除

- **内存不足**：降低 `max_concurrent_count`，或改用更小的 dtype 或变体。
- **首次请求较慢**：首次下载模型（约 1.2GB）和加载可能需要几分钟。
- **检索质量不佳**：确认查询附带了指令前缀，而文档未附带。
