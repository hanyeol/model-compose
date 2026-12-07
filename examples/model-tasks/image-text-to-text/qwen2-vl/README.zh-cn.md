# 图像+文本到文本示例 (Qwen2-VL)

本示例将阿里巴巴的 Qwen2-VL-2B-Instruct 作为通用视觉-语言助手运行,由 model-compose 内置的 image-text-to-text 任务暴露。

> Qwen2-VL 是 Qwen2.5-VL 的上一代。若需更好的 OCR、更高分辨率处理和更强推理,请参考同级目录下的 `qwen25-vl/` 示例。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 Qwen2-VL-2B 的足够资源 (建议 8GB 以上 RAM,强烈推荐 GPU)
- 首次下载模型 (~4.5GB) 需要网络连接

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
     -F "input[prompt]=Describe this image and list the visible objects."
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt`
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is happening in this scene?"}'
   ```

## 组件说明

- **模型**: [Qwen/Qwen2-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct)
- **架构**: `qwen2-vl` (动态分辨率 ViT + Qwen2 语言解码器,2B 参数)
- **能力**: 多轮视觉对话、视觉问答、OCR、文档理解、图表阅读
- **许可证**: Apache-2.0 (权重);Qwen 分级与使用条款请以 HuggingFace 页面为准

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (每次调用单张图像) |
| `prompt` | text | 是 | 针对图像的指令或问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | Qwen2-VL 的回复 |

## 提示

- **更强容量**: 复杂版面的 OCR 和推理可切换到 `Qwen/Qwen2-VL-7B-Instruct` (~16GB VRAM)。
- **确定性答案**: 默认设置了 `do_sample: false`,相同请求会得到稳定输出;若需多样性可改为 `true` 并设置 temperature。
- **更长输出**: 需要 JSON、表格或长文等结构化答案时调高 `max_output_length`。
- **何时换成 Qwen2.5-VL**: 面对 OCR 密集文档、超高分辨率图像或需要视频支持时,新一代可以直接替换升级。

## 故障排查

- **首次请求较慢**: 首次下载权重 (~4.5GB) 并加载需几分钟,之后的请求会复用缓存。
- **内存不足**: 从 7B 退回 2B 检查点,并确认使用了 GPU;CPU 推理可行但较慢。
- **OCR 准确率低 / 漏掉小字**: Qwen2-VL 会在内部对超大图像进行下采样;请裁剪感兴趣区域,或升级到支持更大像素预算的 Qwen2.5-VL。
