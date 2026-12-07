# 文本生成示例 (Qwen3-0.6B)

本示例使用阿里巴巴的 Qwen3-0.6B 在本地生成文本。它是 Qwen3 系列中的小型稠密因果语言模型,适用于设备端生成、提示补全和轻量级指令跟随。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 0.6B 模型的足够资源 (建议 4GB 以上 RAM,GPU 可选)
- 首次下载模型 (~1.2GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "Once upon a time in a distant galaxy"}}'
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入提示语
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"prompt": "Once upon a time in a distant galaxy"}'
   ```

## 组件说明

- **模型**: [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)
- **系列**: Qwen3 (仅解码器稠密 Transformer)
- **参数量**: 约 0.6B
- **上下文长度**: 最高 32,768 tokens
- **语言**: 良好的多语言覆盖 (英文、中文等)
- **适用场景**: 提示补全、草稿生成、设备端助手、轻量级指令跟随
- **许可证**: Apache-2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 包含原始提示的完整生成文本 |

## 提示

- **为何选 0.6B**: Qwen3-0.6B 是 Qwen3 稠密系列中最小的版本,可运行在普通 CPU 或小型 GPU 上。若需更强的推理能力,可升级到 `Qwen/Qwen3-1.7B`、`Qwen/Qwen3-4B` 或 `Qwen/Qwen3-8B`。
- **采样 vs 贪心**: 若想要更有创造性的输出,请设置 `params.do_sample: true` 并配合 `temperature` / `top_p`。默认是贪心解码,结果可复现、速度快。
- **上下文窗口**: Qwen3-0.6B 最多支持 32k tokens。过长提示会线性增加显存和延迟,尽量截断。
- **替代模型**:
  - `Qwen/Qwen3-1.7B` — 更强,仍可在 CPU 上运行
  - `Qwen/Qwen3-4B` — 质量 / 成本平衡
  - `Qwen/Qwen3-8B` — 最佳的通用 Qwen3 稠密模型

## 故障排查

- **输出重复**: 启用采样 (`do_sample: true`) 或加入适度的 `repetition_penalty` (例如 1.1)。
- **内存不足**: 减小 `max_output_length` 或切换到 CPU;0.6B 模型可轻松放入 4GB RAM。
- **首次请求慢**: 首次下载权重 (~1.2GB) 和加载不到一分钟,之后的请求会复用缓存。
