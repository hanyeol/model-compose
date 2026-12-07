# 图像+文本到文本示例 (InternVL)

本示例将 OpenGVLab 的 InternVL2-2B 作为紧凑的中英双语视觉-语言助手运行,由 model-compose 内置的 image-text-to-text 任务暴露。InternVL 在中英混合输入、OCR、图表理解上尤其出色。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 InternVL2-2B 的足够资源 (建议 8GB 以上 RAM,推荐 GPU)
- 首次下载模型 (~4.5GB) 需要网络连接

### Trust Remote Code

InternVL2 仓库包含视觉-文本融合、chunked attention 等自定义建模代码,必须执行这些代码才能构建 pipeline。compose 文件的 `model` 块中已启用 `trust_remote_code: true`。仅对可信任的仓库启用该选项。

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
     -F "input[prompt]=请描述这张图片并指出其中的文字内容。"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt` (中文、英文或中英混合均可)
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [OpenGVLab/InternVL2-2B](https://huggingface.co/OpenGVLab/InternVL2-2B)
- **架构**: `internvl` (InternViT-300M-448px 视觉编码器 + MLP 投影 + InternLM2-chat-1.8B 骨干,~2B 参数)
- **能力**: 中英双语视觉对话、文档理解、图表阅读、OCR
- **许可证**: 模型权重 MIT;骨干相关条款请查阅模型卡

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 |
| `prompt` | text | 是 | 指令或问题 (中、英或混合均可) |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | InternVL 的回复 |

## 提示

- **规模扩展**: 同家族更大的检查点 — `OpenGVLab/InternVL2-8B`、`OpenGVLab/InternVL2-26B`、`OpenGVLab/InternVL2-Llama3-76B` — 推理更强,但显存需求相应提升。
- **高分辨率图像**: InternVL2 采用动态切片 (默认最多 12 片),相比 LLaVA-1.5,在精细文档与信息图上保留更多细节。
- **确定性答案**: `do_sample: false` 保证回答稳定;需要多样性可开启 sampling 并设置 temperature。
- **何时改用 Qwen2.5-VL**: 两者都擅长中文;Qwen2.5-VL 无需 `trust_remote_code`,且原生支持视频。

## 故障排查

- **`trust_remote_code` 相关提示/报错**: 请确认 compose 文件 `model` 块中设置了 `trust_remote_code: true` (本示例已设置)。
- **首次请求较慢**: 首次下载权重 (~4.5GB) 并走自定义代码的加载路径需要几分钟;之后的请求会复用缓存。
- **内存不足**: 通过 HuggingFace 驱动的量化配置以 4-bit 加载,或保持使用 2B 检查点。
