# Image-Text-to-Text 示例 (Reka Edge)

本示例通过 model-compose 内置的 image-text-to-text 任务运行 Reka AI 的 `RekaAI/reka-edge-2603` — 一款面向边缘和移动端部署的视觉-语言模型。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 现代消费级 GPU (通常 6-12GB 显存已足够);该模型亦可在 Apple Silicon 上运行,CPU 可用但吞吐较低
- 首次下载模型需要网络连接

### Trust Remote Code

Reka 的 edge VLM 在其 `auto_map` 下附带自定义建模代码,以便正确构造视觉编码器、投影器和语言模型类。compose 文件的 `model` 块中已启用 `trust_remote_code: true`。仅对可信任的仓库启用该选项。

### Architecture 设置

model-compose 的 HuggingFace 架构枚举没有专门为 Reka edge VLM 设立的条目,因此使用 `architecture: auto`。驱动会将仓库经由 `AutoModelForImageTextToText` 路由,从而拾取仓库 config 中声明的自定义类。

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
     -F "input[prompt]=Describe what you see and read any visible text."
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt`
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is in this picture?"}'
   ```

## 组件说明

- **模型**: [RekaAI/reka-edge-2603](https://huggingface.co/RekaAI/reka-edge-2603)
- **开发方**: Reka AI
- **目标部署**: 边缘与移动端设备 — 针对受限硬件上的低延迟推理进行调优
- **架构**: `auto` (经由 `AutoModelForImageTextToText` 路由;自定义类通过 `auto_map` 声明)
- **能力**: 视觉问答、图像描述、面向端侧的轻量多模态对话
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

- **边缘部署**: Reka edge VLM 针对有限的内存与延迟预算进行了调优,适合在笔记本、Kiosk 或移动后端上执行多模态推理,而非数据中心加速卡。
- **量化友好**: 由于模型本身已较小,8-bit 量化通常可保留大部分质量 — 对更紧的显存预算尤其有用。
- **提示风格**: `"List the objects on the table."` 这类短而明确的提示往往优于长篇开放性的陈述。
- **规模扩展**: 若 edge 检查点无法满足你的用例,可考虑同级示例中的 Qwen2.5-VL-3B 或 LlaVA-Next-Mistral-7B 等中等规模 VLM。

## 故障排查

- **`trust_remote_code` 相关提示/报错**: 请确认 compose 文件 `model` 块中设置了 `trust_remote_code: true` (本示例已设置)。
- **内存不足**: 在上传前降低图像分辨率、启用 8-bit 量化,或切换到 CPU。
- **首次请求较慢**: 首次权重下载与自定义代码加载路径需少许时间,后续请求会复用缓存。
- **输出被截断**: 提高 `max_output_length` (此处默认 512)。
