# 图像生成示例 (Hunyuan-Image)

本示例使用腾讯的 Hunyuan 扩散变换器,通过文本提示生成图像,由 model-compose 内置的 image-generation 任务以 `hunyuan-image` 架构暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 建议使用至少 16GB 显存的 CUDA GPU (1024x1024 bfloat16 下)
- 首次下载模型需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 英文提示
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A jade dragon coiled around a pagoda, ink-wash style"}}' \
     -o output.png

   # 中文提示 — Hunyuan 对中文提示支持尤佳
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "一只在竹林中休息的熊猫,水墨画风格,留白构图"}}' \
     -o output.png
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入中文或英文 `prompt`,可选设置 `seed`、`negative_prompt` 或尺寸
   - 点击 "Run Workflow" 获取 `.png` 文件

## 组件说明

- **模型**: [tencent/HunyuanDiT](https://huggingface.co/tencent/HunyuanDiT)
- **架构**: `hunyuan-image` (搭载多语言文本编码器的 Hunyuan 扩散变换器)
- **原生分辨率**: 1024x1024 (支持 16:9、9:16、4:3、3:4 分桶)
- **许可证**: Tencent Hunyuan Community License (商业使用请以模型卡为准)
- **优势**: 中英双语提示处理能力强,擅长书法与水墨风格

### 输入参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `prompt` | text | — | 正向提示 (中文或英文) |
| `negative_prompt` | text | (无) | 需要避免的内容 |
| `width` | integer | 1024 | 输出图像宽度 (像素) |
| `height` | integer | 1024 | 输出图像高度 (像素) |
| `seed` | integer | (无) | 用于可复现的随机种子 |
| `inference_steps` | integer | 50 | 去噪步数 |
| `distilled_guidance_scale` | number | 3.25 | Hunyuan 自适应投影混合 guidance scale |

## 提示

- **多语言提示**: Hunyuan 使用双语文本编码器训练,中文原文提示通常比翻译后的英文提示更能呈现文化细节。
- **步数**: 40-60 步为质量最佳区间,超过 70 步几乎无改善。
- **模型变体**: 将 `model` 字段改为具体的 Hunyuan-Image 版本 (例如 `tencent/HunyuanImage-2.1`),即可使用具备更高分辨率输出的新两阶段检查点。

## 故障排查

- **找不到 Pipeline**: 确认当前 `diffusers` 版本提供 `HunyuanImagePipeline`,如版本偏旧请升级。
- **内存不足**: 在组件中添加 `cpu_offload: model`,把 `width`/`height` 降到 768,或降低 `inference_steps`。
- **首次请求较慢**: 首次下载权重并构建 pipeline 需要几分钟,之后的请求会复用缓存。
