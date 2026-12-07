# NVIDIA NV-Embed 示例

本示例使用 NVIDIA 的 `NV-Embed-v2` 模型在本地生成文本嵌入。NV-Embed 是一款基于解码器结构的嵌入模型，长期位居 MTEB 排行榜前列，具有出色的零样本检索质量。

## 前置条件

- 已安装 model-compose 并可在 PATH 中使用
- 强烈建议具备至少 16GB 显存的 CUDA GPU（模型占用约 15GB）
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

- **系列**：NVIDIA NV-Embed
- **仓库**：[nvidia/NV-Embed-v2](https://huggingface.co/nvidia/NV-Embed-v2)
- **输出维度**：4096
- **最大序列长度**：32,768 tokens
- **语言**：以英文为主
- **许可证**：CC-BY-NC-4.0（非商用）

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 4096 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

NV-Embed 具备任务与指令感知能力。查询时请使用模型卡片推荐的检索指令模板，文档则无需指令直接嵌入即可获得更好的效果。请注意该模型为非商用许可，商业部署前务必确认使用条款。

## 故障排除

- **下载时需要 trust_remote_code**：示例已设置 `trust_remote_code: true`。
- **内存不足**：NV-Embed-v2 模型较大，请使用显存足够的 GPU；仅有 CPU 时，可考虑 BGE、GTE 等更小的模型。
- **首次请求较慢**：首次下载模型（约 15GB）和加载可能需要数分钟。
