# 截图转文本示例 (Pix2Struct)

本示例使用 Google 的 Pix2Struct 将截图、图表和 UI 解析为结构化文本,由 model-compose 内置的 image-to-text 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 Pix2Struct base 的足够资源 (建议 6GB 以上 RAM,GPU 可选)
- 首次下载模型 (~1.1GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/screenshot.png"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传截图、图表或 UI 图像
   - 可选填入短 `prompt` (Pix2Struct 会将其作为图像顶部的 header 渲染到图上)
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/screenshot.png"}'
   ```

## 组件说明

- **模型**: [google/pix2struct-base](https://huggingface.co/google/pix2struct-base)
- **架构**: `pix2struct` (ViT 编码器 + T5 风格解码器,预训练目标为 screenshot-to-HTML)
- **参数量**: 约 282M
- **思路**: 无需 OCR,直接读取图像并输出结构化文本;prompt 以 header 形式渲染到图上,模型再"读"它
- **许可证**: Apache-2.0

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 截图、图表或 UI 图像 |
| `prompt` | text | 否 | 可选任务 header (如 `"Answer the following question: ..."`),会被渲染到图像上 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | Pix2Struct 生成的结构化文本 |

## 提示

- **任务专用检查点**: base 检查点为通用预训练。实际使用时请选择微调版:
  - `google/pix2struct-chartqa-base` — 图表问答
  - `google/pix2struct-docvqa-base` — 文档 VQA
  - `google/pix2struct-infographics-vqa-base` — 信息图 VQA
  - `google/pix2struct-screen2words-base` — 截图摘要
- **Header 提示**: 与其他 VLM 不同,Pix2Struct 将提示直接绘制到图像顶部再"读取"。请让提示保持简短、形似任务。
- **图像长宽比**: 原生支持长截图 (网页、聊天记录),无需切片。

## 故障排查

- **真实任务下输出为空或 HTML 风格**: 很可能仍是 `pix2struct-base`;请换成任务专用微调。
- **首次请求较慢**: 首次下载权重 (~1.1GB) 并加载约需一分钟,之后的请求会复用缓存。
- **自然照片上文字乱码**: Pix2Struct 预训练目标是渲染后的页面,对自然照片表现较差。场景描述请改用 BLIP-2 或 GIT。
