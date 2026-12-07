# Jina Embeddings 示例

本示例使用 Jina AI 的 `jina-embeddings-v2-base-en` 模型在本地生成文本嵌入。v2 base 使用结合 ALiBi 注意力的 BERT 主干，可处理最长 8,192 tokens 的输入。

## 前置条件

- 已安装 model-compose 并可在 PATH 中使用
- 运行嵌入模型所需的系统资源（建议 4GB 以上内存）
- 首次下载模型所需的网络连接
- 该模型包含自定义建模代码，`model-compose.yml` 中已启用 `trust_remote_code`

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

- **系列**：Jina Embeddings
- **仓库**：[jinaai/jina-embeddings-v2-base-en](https://huggingface.co/jinaai/jina-embeddings-v2-base-en)
- **输出维度**：768
- **最大序列长度**：8,192 tokens
- **语言**：英文（另有多语言和代码变体）
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

Jina Embeddings v2 不需要指令前缀，查询与文档采用相同方式嵌入。8K 的上下文窗口非常适合长文档检索，可以让你用更少、更大的段落进行切分。

## 故障排除

- **下载时需要 trust_remote_code**：示例已设置 `trust_remote_code: true`。
- **内存不足**：改用更小的 `jinaai/jina-embeddings-v2-small-en`。
- **首次请求较慢**：首次下载模型（约 550MB）和加载需一分钟左右。
