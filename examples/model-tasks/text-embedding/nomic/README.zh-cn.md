# Nomic Embed Text 示例

本示例使用 Nomic AI 的 `nomic-embed-text-v1.5` 模型在本地生成文本嵌入。v1.5 采用 Matryoshka 表示学习，无需重新训练即可将输出截断到更低维度。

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
     -d '{"input": {"text": "search_query: Machine learning is transforming technology"}}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入参数
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"text": "search_query: Machine learning is transforming technology"}'
   ```

## 组件详情

- **系列**：Nomic Embed
- **仓库**：[nomic-ai/nomic-embed-text-v1.5](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)
- **输出维度**：768（可通过 Matryoshka 截断为 512/256/128/64）
- **最大序列长度**：8,192 tokens
- **语言**：英文
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

Nomic Embed **必须**使用任务前缀：检索查询用 `search_query: `，文档用 `search_document: `，分类输入用 `classification: `，聚类用 `clustering: `。前缀不匹配会影响效果。

## 故障排除

- **下载时需要 trust_remote_code**：示例已设置 `trust_remote_code: true`。
- **内存不足**：使用更小的 Matryoshka 维度来截断嵌入。
- **检索质量不佳**：确认所有输入都带有正确的任务前缀。
