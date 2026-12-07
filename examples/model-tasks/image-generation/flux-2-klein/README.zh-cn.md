# 图像生成示例 (FLUX.2 Klein)

本示例使用 Black Forest Labs 的 FLUX.2 Klein (4B) 从文本提示生成图像。该模型是 FLUX.2-dev 的开放权重、更高效的兄弟版本,由 model-compose 内置的 image-generation 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 建议使用至少 16GB 显存的 GPU (文本编码器会被 CPU 卸载)
- 首次下载模型 (~9GB) 需要网络连接

> 与 FLUX.2-dev 不同,FLUX.2 Klein 采用开放许可发布,下载时无需 `HF_TOKEN`。若 HuggingFace 缓存已配置好,可直接运行本示例。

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
     -d '{"input": {"prompt": "A moody rainy street in Tokyo at night, neon reflections, 35mm film look"}}' \
     -o output.png
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入 `prompt`,可选设置 `seed`、`guidance_scale` 或尺寸
   - 点击 "Run Workflow" 获取 `.png` 文件

## 组件说明

- **模型**: [black-forest-labs/FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B)
- **架构**: FLUX.2 Klein (rectified-flow transformer,~4B 参数) + 多层文本编码器
- **原生分辨率**: 1024x1024;1:1、4:3、3:2、16:9 均表现稳健
- **许可证**: 开放权重 FLUX.2 社区许可 (请以 HuggingFace 模型页面为准)
- **推荐设置**: 推理 50 步,guidance 4.0,max sequence length 512

### 输入参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `prompt` | text | — | 描述目标图像的正向提示 |
| `width` | integer | 1024 | 输出图像宽度 (像素) |
| `height` | integer | 1024 | 输出图像高度 (像素) |
| `seed` | integer | (无) | 用于可复现的随机种子 |
| `inference_steps` | integer | 50 | 去噪步数 |
| `guidance_scale` | number | 4.0 | Classifier-free guidance scale |

## 提示

- **显存规划**: 4B 参数的 Klein 在文本编码器卸载下可在 16GB 显卡上轻松运行。24GB 以上显卡可移除 `cpu_offload` 以降低延迟。
- **更大 / 更高质量的变体**: 若追求最高保真,可切换到受限的兄弟示例 `flux-2/` (FLUX.2-dev)。
- **图像修复**: FLUX.2 Klein 也通过 `method: inpaint` 支持 inpainting;完整参数见 image-generation action schema。
- **提示词风格**: 长句、自然语言提示优于堆叠 tag。

## 故障排查

- **找不到模型**: 若 HuggingFace Hub 报告仓库不存在,请检查是否已登录 (`huggingface-cli login`),或模型 ID 是否被重命名,可在 Black Forest Labs 页面查阅当前名称。
- **内存不足**: 降低 `width`/`height`,切换到 `cpu_offload: model`,或添加 4-bit/8-bit 量化配置。
- **首次请求较慢**: 首次下载权重 (~9GB) 并构建 pipeline 需要几分钟,之后的请求会复用缓存。
