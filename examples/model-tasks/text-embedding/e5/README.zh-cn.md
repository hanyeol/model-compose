# E5 文本嵌入示例

本示例使用微软的 E5（EmbEddings from bidirectional Encoder representations）模型在本地生成文本嵌入。E5 在大规模网页语料上通过弱监督对比学习训练，在检索任务上表现尤为出色。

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
     -d '{"input": {"text": "query: Machine learning is transforming technology"}}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入参数
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"text": "query: Machine learning is transforming technology"}'
   ```

## 组件详情

- **系列**：E5（Microsoft）
- **仓库**：[intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2)
- **输出维度**：768
- **最大序列长度**：512 tokens
- **语言**：英文（多语言变体 `intfloat/multilingual-e5-base` 可用）
- **许可证**：MIT

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

E5 **必须**使用输入前缀：查询请加 `query: `，文档请加 `passage: `，否则检索质量会明显下降。前缀约定相同的更小版本 `e5-small-v2` 和更大版本 `e5-large-v2` 也可直接替换使用。

## 故障排除

- **检索质量不佳**：确认每条输入都正确加上了 `query: ` 或 `passage: ` 前缀。
- **内存不足**：改用更轻量的 `intfloat/e5-small-v2`。
- **首次请求较慢**：首次下载模型（约 440MB）和加载需一分钟左右。
