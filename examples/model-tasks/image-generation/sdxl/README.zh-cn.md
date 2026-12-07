# 图像生成示例 (Stable Diffusion XL)

本示例使用 Stability AI 的 Stable Diffusion XL base 1.0,通过文本提示生成 1024x1024 图像,由 model-compose 内置的 image-generation 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 强烈建议使用至少 10GB 显存的 GPU (fp16 下的 1024x1024 SDXL)
- 首次下载模型 (~7GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 默认 1024x1024 渲染
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A cinematic shot of a red fox in a snowy forest, golden hour"}}' \
     -o output.png

   # 使用固定种子和负面提示的可复现渲染
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A neon-lit street in Tokyo at night", "negative_prompt": "blurry, watermark, text", "seed": 42}}' \
     -o output.png
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入 `prompt`,可选设置 `negative_prompt`、`seed` 或 `guidance_scale`
   - 点击 "Run Workflow" 获取 `.png` 文件

## 组件说明

- **模型**: [stabilityai/stable-diffusion-xl-base-1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0)
- **架构**: SDXL (CLIP-L + OpenCLIP-G 双文本编码器, UNet + VAE)
- **原生分辨率**: 1024x1024 (1152x896、896x1152、1216x832、832x1216 效果也很好)
- **许可证**: CreativeML Open RAIL++-M
- **参数量**: UNet 约 3.5B + 文本编码器约 800M

### 输入参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `prompt` | text | — | 描述目标图像的正向提示 |
| `negative_prompt` | text | (无) | 需要在图像中避免的内容 |
| `width` | integer | 1024 | 输出图像宽度 (像素) |
| `height` | integer | 1024 | 输出图像高度 (像素) |
| `seed` | integer | (无) | 用于可复现的随机种子 |
| `inference_steps` | integer | 30 | 去噪步数 |
| `guidance_scale` | number | 7.5 | Classifier-free guidance 强度 |

## 提示

- **长宽比**: SDXL 在特定分桶分辨率上训练,建议优先使用 1024x1024、1152x896、896x1152、1216x832、832x1216。
- **负面提示**: 应简短且具体 (`"blurry, watermark, text"`),而不是堆叠形容词。
- **步数与质量**: 25-40 步是 base 模型的最佳区间,超过 50 步几乎无改善。
- **Refiner**: 本示例仅使用 SDXL base。如需 Refiner 阶段,可链接另一个指向 `stabilityai/stable-diffusion-xl-refiner-1.0` 的组件。

## 故障排查

- **内存不足**: 将 `width`/`height` 降至 768,在组件中启用 `cpu_offload: model`,或换用更大显存的 GPU。
- **首次请求较慢**: 首次下载权重 (~7GB) 及构建 pipeline 可能需要几分钟,之后的请求会复用缓存。
- **色彩发白或面部塑料感**: 将 `guidance_scale` 降到 5-6,并将 `inference_steps` 调到 40。
