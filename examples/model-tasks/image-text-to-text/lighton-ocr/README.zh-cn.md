# 文档 OCR 示例 (LightOnOCR-2 1B)

本示例将一页文档图像输入 LightOnAI 的 LightOnOCR-2 1B 执行文档 OCR。该模型是一款专为文档忠实转写而调优的小型视觉-语言模型,通过 model-compose 内置的 image-text-to-text 任务在本地运行。

## 前置条件

- 已安装 model-compose 并加入 PATH
- Python 环境具备 **`transformers >= 5.0`** (LightOnOCR-2 的 processor/model 类仅在 5.0+ 可用)
- 建议使用至少 6GB 显存的 GPU (CPU 亦可,但吞吐较低)
- 首次下载模型 (~2GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 转写文档图像 (默认输出纯文本)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png"

   # 使用指令提示 — 例如要求以 Markdown 保留排版
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Extract the text and preserve headings as Markdown."
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传文档页图像 (PNG、JPEG 或由 PDF 栅格化的图像)
   - 可选输入 `prompt` 引导输出格式
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [lightonai/LightOnOCR-2-1B](https://huggingface.co/lightonai/LightOnOCR-2-1B)
- **架构**: `lighton-ocr` (视觉编码器 + 约 1B 解码器,基于多语言文档语料训练)
- **优势**: 密集排版、多栏页面、印刷+手写混合文档
- **语言**: 多语言 (拉丁字母语言表现突出,同时支持多种非拉丁文字 — 以模型卡为准)
- **许可证**: Apache-2.0

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 文档页图像 (PNG、JPEG 等) |
| `prompt` | text | 否 | 可选的格式化指令 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 从页面转写出的文本内容 |

## 提示

- **格式化提示**: 模型能良好响应简短指令,例如 `"以 Markdown 管道保留表格"` 或 `"输出纯文本且不保留连字符"`。
- **多页文档**: 将 PDF 每页独立栅格化,然后逐页调用工作流并拼接结果。
- **非拉丁文字**: 在提示中明确书写系统 (例如 `"Output Korean Hangul characters, no romanization."`),可在混排页面上提升忠实度。

## 故障排查

- **加载时 `transformers` 版本错误**: 升级到 5.0 版本线;更早的版本不提供 LightOnOCR-2 依赖的 processor/model 类。
- **输出乱码或被截断**: 提高 `max_output_length` (示例默认 2048)。
- **内存不足**: 切换到 `device: cpu`,或在组件中启用量化 — 1B 权重可平滑量化到 8-bit。
