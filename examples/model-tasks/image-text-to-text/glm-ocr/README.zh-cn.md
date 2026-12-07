# 文档 OCR 示例 (GLM-OCR)

本示例将一页文档图像输入智谱 AI 的 GLM-OCR 执行文档 OCR。GLM-OCR 是一款专为文档忠实转写而优化的视觉-语言模型,通过 model-compose 内置的 image-text-to-text 任务在本地运行。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 GLM-OCR 所需的充足资源 (推荐:12GB 以上显存的 GPU;CPU 亦可,但吞吐较低)
- 首次下载模型需要网络连接

### Trust Remote Code

GLM-OCR 在其 `auto_map` 下附带自定义建模代码,以便为 OCR 推理正确构造 processor 和 model 类。compose 文件的 `model` 块中已启用 `trust_remote_code: true`。仅对可信任的仓库启用该选项。

### Architecture 设置

model-compose 的 HuggingFace 架构枚举没有专门为 GLM-OCR 设立的条目,因此使用 `architecture: auto`。驱动会将仓库经由 `AutoModelForImageTextToText` 路由,从而拾取仓库 config 中声明的自定义类。

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 默认转写 — 提取页面文本
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Transcribe the document content."

   # 请求 Markdown 结构化输出
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Extract the text and preserve headings and tables as Markdown."
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传文档页图像 (PNG、JPEG 或由 PDF 栅格化的图像)
   - 输入 `prompt` 引导输出格式
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [zai-org/GLM-OCR](https://huggingface.co/zai-org/GLM-OCR)
- **开发方**: 智谱 AI (`zai-org`)
- **架构**: `auto` (经由 `AutoModelForImageTextToText` 路由)
- **特长**: 文档 OCR — 纯文本转写、保留排版的提取、表格与公式识别
- **语言**: 中英双语覆盖突出;同时处理混排版面和密集页面
- **许可证**: 以 HuggingFace 模型卡上的最新条款为准

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 文档页图像 (PNG、JPEG 等) |
| `prompt` | text | 是 | 如 "Transcribe the document content." 的指令或格式引导请求 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 从页面转写出的文本内容 |

## 提示

- **格式化提示**: GLM-OCR 能良好响应简短指令,例如 `"以 Markdown 管道保留表格"`、`"数学公式输出为 LaTeX"`、`"输出纯文本且不保留连字符"`。
- **中文文档**: GLM-OCR 对 CJK 页面尤其出色,可以直接用中文发出请求 (例如 `"请转写文档内容，并保留标题层级。"`)。
- **多页文档**: 将 PDF 每页独立栅格化,然后逐页调用工作流并拼接结果。
- **确定性响应**: `do_sample: false` 可使转写结果可复现;仅在需要改写表达时启用采样。

## 故障排查

- **`trust_remote_code` 相关提示/报错**: 请确认 compose 文件 `model` 块中设置了 `trust_remote_code: true` (本示例已设置)。
- **输出乱码或被截断**: 提高 `max_output_length` (此处默认 2048;整页 A4 可能需要更大的值)。
- **内存不足**: 降低输入分辨率、切换到 `device: cpu`,或在组件中启用量化。
- **首次请求较慢**: 首次权重下载与自定义代码加载路径需数分钟,后续请求会复用缓存。
