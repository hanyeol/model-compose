# 图像+文本到文本示例 (Idefics3)

本示例将 HuggingFace 的 Idefics3-8B-Llama3 作为视觉-语言助手运行,由 model-compose 内置的 image-text-to-text 任务暴露。Idefics3 采用 SigLIP 视觉编码器 + Llama-3 8B 骨干,原生支持多图交错对话。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 建议使用至少 20GB 显存的 GPU (float16 推理,权重约 16GB + 激活)
- 首次下载模型 (~16GB) 需要网络连接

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
     -F "input[prompt]=What is the subject doing, and what mood does the image convey?"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入 `prompt`
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [HuggingFaceM4/Idefics3-8B-Llama3](https://huggingface.co/HuggingFaceM4/Idefics3-8B-Llama3)
- **架构**: `idefics3` (SigLIP 视觉编码器 + Perceiver resampler + Llama-3 8B 对话骨干,~8B 参数)
- **能力**: 多图交错对话、视觉问答、OCR、图表/文档理解、场景描述
- **许可证**: Apache-2.0 (骨干还受 Meta Llama 3 Community License 约束,请查看模型卡)

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (本示例每次调用一张图像) |
| `prompt` | text | 是 | 针对图像的指令或问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | Idefics3 的回复 |

## 提示

- **优势**: Idefics3 在文档理解、图表阅读以及"多图像+夹叙文字"的交错推理上表现特别好。
- **多图输入**: image-text-to-text schema 支持每个 prompt 带多张图像;若要做对比式问答,可扩展 action 传入 `image: [...]`。
- **骨干替代**: `HuggingFaceM4/Idefics2-8b` 使用较轻的 Mistral-7B 骨干,适合 Llama-3 许可受限或希望降低显存的场景。
- **确定性答案**: 默认 `do_sample: false` 提供可复现输出;需要多样可改为 `true` 并设置 temperature。

## 故障排查

- **首次请求较慢**: 首次下载权重 (~16GB) 并加载需几分钟,之后的请求会复用缓存。
- **内存不足**: 用 HuggingFace 驱动的量化配置以 4-bit 加载,或改用更小的模型如 `HuggingFaceM4/Idefics2-8b`。
- **多语言输出乱码**: Idefics3 在英文下最强;若 CJK 占比高,请改用 Qwen2.5-VL 或 InternVL。
