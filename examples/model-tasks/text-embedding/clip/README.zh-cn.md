# CLIP 文本嵌入示例

本示例使用 OpenAI 的 CLIP（Contrastive Language-Image Pre-training）模型在本地生成文本嵌入。CLIP 的文本编码器与图像编码器共享同一个嵌入空间，因此此处生成的文本嵌入可以直接与 CLIP 图像嵌入比较，用于跨模态检索。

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
     -d '{"input": {"text": "a photo of a cat"}}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入参数
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"text": "a photo of a cat"}'
   ```

## 组件详情

- **系列**：CLIP（OpenAI）
- **仓库**：[openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- **输出维度**：512
- **最大序列长度**：77 tokens
- **语言**：以英文为主
- **许可证**：MIT

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 512 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

CLIP 的文本塔使用较短的图像标题训练，77 tokens 的长度限制较为严格，过长的输入会使质量下降。像 `a photo of ...`、`a diagram of ...` 这样简短、描述性强的标题，更容易与 CLIP 图像嵌入产生较高的跨模态相似度。

## 故障排除

- **输入被截断**：输入上限为 77 tokens，请对过长文本做切分或缩短。
- **首次请求较慢**：首次下载模型（约 600MB）和加载需一分钟左右。
- **长文档质量较差**：CLIP 不适合长文本检索，可改用 BGE、E5 等纯文本嵌入模型。
