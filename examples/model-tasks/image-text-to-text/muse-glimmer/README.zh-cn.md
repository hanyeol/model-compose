# Image-Text-to-Text 示例 (Muse-Glimmer 30B)

本示例以通用多模态助手的身份运行由 OpenRouter 精选的视觉-语言模型 `meta-models/Muse-Glimmer-30B`,通过 model-compose 内置的 image-text-to-text 任务对外暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 ~30B VLM 所需的充足资源:多 GPU 节点、单张大显存加速卡 (48GB 以上显存),或配合量化的较小 GPU
- 首次下载模型需要网络连接

### Architecture 设置

model-compose 的 HuggingFace 架构枚举没有专门为 Muse-Glimmer 设立的条目,因此使用 `architecture: auto`。驱动会将仓库经由 `AutoModelForImageTextToText` 路由,从而选用仓库 config 中声明的合适的 processor 与 model 类。

### OpenRouter 精选

Muse-Glimmer 由 OpenRouter 的 `meta-models` 命名空间精选并发布。OpenRouter 聚合并路由上游权重;使用 HuggingFace 驱动将直接拉取其托管副本并在本地运行 — 一旦权重落盘,推理即无需 OpenRouter API 密钥。

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=Describe the scene and list any text visible in the image."
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt`
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is unusual about this picture?"}'
   ```

## 组件说明

- **模型**: [meta-models/Muse-Glimmer-30B](https://huggingface.co/meta-models/Muse-Glimmer-30B)
- **发布方**: `meta-models` (OpenRouter 精选合集)
- **近似参数量**: 约 300 亿
- **架构**: `auto` (经由 `AutoModelForImageTextToText` 路由)
- **能力**: 通用视觉问答、图像描述、图表与示意图推理、广泛的世界知识
- **许可证**: 以 HuggingFace 模型卡为准

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (PNG、JPEG 等) |
| `prompt` | text | 是 | 关于图像的指令或问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 基于图像的模型响应 |

## 提示

- **硬件预算**: float16 下 ~30B 权重约占 60GB。通过在组件上启用量化 (4-bit / 8-bit) 可在较小硬件上运行。
- **确定性响应**: `do_sample: false` 可保持响应稳定。希望表达更丰富时可启用采样并设置 temperature。
- **提示风格**: Muse-Glimmer 对指令式提示响应良好;诸如 `"Explain step by step what the diagram shows."` 的思路引导式请求往往能获得更详细的答复。
- **更小的替代方案**: 若无需 30B 权重,仅需类似能力,可尝试同级示例中的 Qwen2.5-VL-7B 或 Llava-Next-7B。

## 故障排查

- **加载时内存不足**: 通过 HuggingFace 驱动启用量化 (4-bit nf4 或 8-bit),或迁移到更大显存 GPU / 多 GPU 配置。
- **首次请求较慢**: 30B 模型的初次权重下载较大;后续请求会复用缓存。
- **输出被截断**: 提高 `max_output_length` (此处默认 512)。
- **响应不符合预期**: 使用更具体的提示,或启用采样以获得更丰富的变体。
