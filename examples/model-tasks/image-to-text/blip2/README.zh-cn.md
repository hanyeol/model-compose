# 图像描述示例 (BLIP-2)

本示例使用 Salesforce 的 BLIP-2 (OPT-2.7B) 为图像生成描述或回答关于图像的自然语言问题,由 model-compose 内置的 image-to-text 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 BLIP-2 的足够资源 (建议 12GB 以上 RAM,强烈建议 GPU)
- 首次下载模型需要网络连接 (float32 ~15GB,float16 ~8GB)

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 图像描述
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"

   # 零样本视觉问答
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=Question: What is the person doing? Answer:"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像
   - 做 VQA 时按 `Question: ... Answer:` 模板填写 `prompt`
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [Salesforce/blip2-opt-2.7b](https://huggingface.co/Salesforce/blip2-opt-2.7b)
- **架构**: `blip2` (冻结的 ViT-g 视觉编码器 + Q-Former + 冻结的 OPT-2.7B 解码器)
- **参数量**: 总计约 3.7B (2.7B 冻结 LLM + 约 1B 视觉/Q-Former)
- **能力**: 图像描述、零样本视觉问答、按提示生成描述
- **许可证**: MIT

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (JPEG、PNG 等) |
| `prompt` | text | 否 | 可选提示;做 VQA 时使用 `Question: ... Answer:` 格式 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | BLIP-2 生成的描述或答案 |

## 提示

- **提示格式**: 做视觉问答时,BLIP-2 是基于 `Question: ... Answer:` 模板训练的,自由形式的提示通常效果较差。
- **其他变体**: `Salesforce/blip2-opt-2.7b-coco` 针对描述任务进行了微调,生成的描述更简洁;`Salesforce/blip2-flan-t5-xl` 将 OPT 替换为 FLAN-T5,更擅长遵循指令。
- **相比 BLIP-1**: BLIP-2 比基础 BLIP 示例约大 10 倍,但能生成明显更详细、更具上下文感的描述。
- **显存**: 以 float16 加载时模型约占用 ~8GB VRAM;考虑延迟请优先使用 GPU 推理。

## 故障排查

- **重复或空答案**: 请改用 `Question: ... Answer:` 模板,或缩短问题。
- **首次请求较慢**: 首次下载权重 (~8-15GB) 并加载需几分钟,之后的请求会复用缓存。
- **内存不足**: 以 float16 加载 `Salesforce/blip2-opt-2.7b`,或在 CPU 上运行 (延迟可能达到几秒)。
