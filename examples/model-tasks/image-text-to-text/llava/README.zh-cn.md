# 图像+文本到文本示例 (LLaVA 1.5)

本示例运行开源的 LLaVA-1.5-7B 视觉-语言助手,由 model-compose 内置的 image-text-to-text 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 建议使用至少 16GB 显存的 GPU (float16 推理)
- 首次下载模型 (~14GB) 需要网络连接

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
     -F "input[prompt]=What is unusual about this picture?"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt`
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "Describe the setting in two sentences."}'
   ```

## 组件说明

- **模型**: [llava-hf/llava-1.5-7b-hf](https://huggingface.co/llava-hf/llava-1.5-7b-hf)
- **架构**: `llava` (CLIP ViT-L/14 视觉编码器 + 2 层 MLP 投影 + Vicuna-7B / Llama-2 对话骨干,~7B 参数)
- **能力**: 视觉对话、VQA、场景描述、通用多模态指令遵循
- **许可证**: Llama 2 Community License (完整条款请以 HuggingFace 页面为准)

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 |
| `prompt` | text | 是 | 针对图像的指令或问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | LLaVA 的回复 |

## 提示

- **提示词风格**: LLaVA-1.5 在视觉指令数据上微调,短小自然语言提示效果佳。驱动会自动用模型对话模板包装提示。
- **高分辨率图像**: LLaVA-1.5 将图像边长固定为 336 像素;大/复杂版面或 OCR 场景请改用通过切片放宽该限制的同级示例 `llava-next/`。
- **更大骨干**: 显存充裕时可换为 `llava-hf/llava-1.5-13b-hf` (~26GB),推理质量显著提升。
- **确定性 vs. 多样性**: `do_sample: false` 保证答案稳定;需要更多样可开启 sampling 并设置 temperature。

## 故障排查

- **首次请求较慢**: 首次下载权重 (~14GB) 并加载需几分钟,之后的请求会复用缓存。
- **内存不足**: 通过 HuggingFace 驱动的量化配置切换到 4-bit/8-bit,或改用更轻量的 `llava-hf/bakLlava-v1-hf`。
- **OCR / 密集文字丢失**: LLaVA-1.5 会下采样到 336x336;OCR 密集输入请用 LLaVA-NeXT 或 Qwen2-VL。
