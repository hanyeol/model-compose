# SigLIP 文本嵌入示例

本示例使用谷歌的 SigLIP（Sigmoid Loss for Language-Image Pre-training）模型在本地生成文本嵌入。SigLIP 用 Sigmoid 损失替换了 CLIP 的 Softmax 对比损失，在同等规模下通常能取得更好的零样本和检索性能。与 CLIP 一样，其文本与图像编码器共享同一嵌入空间，可用于跨模态检索。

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

- **系列**：SigLIP（Google）
- **仓库**：[google/siglip-base-patch16-256](https://huggingface.co/google/siglip-base-patch16-256)
- **输出维度**：768
- **最大序列长度**：64 tokens
- **语言**：以英文为主
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

SigLIP 的文本长度限制为 64 tokens，比 CLIP 的 77 更严格。与 SigLIP 图像嵌入联合使用时，建议采用 `a photo of ...`、`a diagram of ...` 等简洁、描述性强的标题。若需要多语言，可选用 Hub 上的 SigLIP 2 或 mSigLIP 检查点。

## 故障排除

- **输入被截断**：输入上限为 64 tokens，请在嵌入前缩短长文本。
- **首次请求较慢**：首次下载模型（约 600MB）和加载需一分钟左右。
- **长文档检索质量较差**：SigLIP 面向标题式短文本，长文检索请改用纯文本嵌入模型。
