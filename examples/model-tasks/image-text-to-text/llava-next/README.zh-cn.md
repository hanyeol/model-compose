# 图像+文本到文本示例 (LLaVA-NeXT / v1.6)

本示例运行基于 Mistral-7B 骨干的 LLaVA-NeXT (v1.6),由 model-compose 内置的 image-text-to-text 任务暴露。相比 LLaVA-1.5,NeXT 通过对输入切片以支持更高分辨率,在 OCR、图表和密集场景上表现明显更好。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 建议使用至少 16GB 显存的 GPU (float16 推理)
- 首次下载模型 (~15GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/document.png" \
     -F "input[prompt]=Summarize the key points of this document."
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt`
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [llava-hf/llava-v1.6-mistral-7b-hf](https://huggingface.co/llava-hf/llava-v1.6-mistral-7b-hf)
- **架构**: `llava-next` (多切片 CLIP ViT 视觉编码器 + Mistral-7B 对话骨干,~7B 参数)
- **能力**: 视觉对话、VQA、OCR、文档/图表/信息图理解、密集场景描述
- **许可证**: Mistral 骨干遵循 Apache-2.0 + LLaVA 微调条款 (见 HuggingFace 页面)

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (每次调用单张图像) |
| `prompt` | text | 是 | 针对图像的指令或问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | LLaVA-NeXT 的回复 |

## 提示

- **高分辨率处理**: LLaVA-NeXT 将输入分成多个切片外加一个全局视图,相比 LLaVA-1.5 能在宽屏截图或精细文档中保留更多细节。
- **骨干选择**:
  - `llava-hf/llava-v1.6-mistral-7b-hf` — 平衡的英文默认方案 (本示例)
  - `llava-hf/llava-v1.6-vicuna-7b-hf` — Vicuna 7B 骨干
  - `llava-hf/llama3-llava-next-8b-hf` — Llama-3 8B 骨干,推理更强
  - `llava-hf/llava-v1.6-34b-hf` — Yi 34B 骨干,质量最高但 fp16 需约 70GB 显存
- **确定性答案**: `do_sample: false` 保证答案稳定;需要多样性可改为 `true` 并设置 temperature。
- **何时改用 Qwen2-VL / Qwen2.5-VL**: Qwen 原生支持视频与多图对话;LLaVA-NeXT 仅支持单图。

## 故障排查

- **首次请求较慢**: 首次下载权重 (~15GB) 并加载需几分钟,之后的请求会复用缓存。
- **内存不足**: 使用 HuggingFace 驱动的量化配置加载 4-bit,或若原本尝试 34B 变体请回退到 Mistral-7B。
- **仍漏掉小字**: 切片并非无限制;请裁剪感兴趣区域,或在上游加入支持版面感知的 OCR 模型。
