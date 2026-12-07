# 图文到文本示例 (Qwen3.6-27B)

本示例在本地运行阿里巴巴的 Qwen3.6-27B 作为视觉-语言模型,根据输入图像回答文本提示。Qwen3.6-27B 是一款中等体量的旗舰 VLM,面向强多模态推理、文档理解与基于图像的对话。

## 前置条件

- 已安装 model-compose 并加入 PATH
- fp16 推理**至少需要 48GB 显存的 GPU** (如 A6000、A100 40/80GB、H100);8-bit / 4-bit 量化可将显存压至 24GB 以下
- 系统内存:建议 64GB 以上
- 首次下载模型 (~55GB) 需要网络连接

> 由于 DSL 尚未提供专门的 `qwen3-vl` 架构,本示例使用 `architecture: auto`。HuggingFace 驱动会根据仓库的 config 自动解析正确的 processor 与模型类。

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "prompt": "Describe what is happening in this image."}'
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像并输入提示
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "prompt": "Describe this image."}'
   ```

## 组件说明

- **模型**: [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B)
- **系列**: Qwen3.6 视觉-语言 Transformer (稠密,动态图像分辨率)
- **参数量**: 约 27B
- **能力**: 开放式 VQA、图像描述、文档 / 图表 / UI 理解、基于图像的推理
- **许可证**: 请参阅 HuggingFace 模型卡
- **动作默认值**: `max_output_length: 512`,`do_sample: false` (确定性)

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 基于图像对提示作出的模型回复 |

## 提示

- **为何选择 27B**: 27B 介于小型 (3B、7B) 与旗舰 (72B+) Qwen VLM 之间,是甜蜜点。推理与 OCR 能力远强于小型版本,同时经过适度量化即可在单 GPU 上提供服务。
- **显存预算**:
  - fp16 bf16: ~55GB (需 A100 80GB / H100 或多卡分片)
  - int8: ~28-30GB (可装入 A6000 48GB 或 H100)
  - int4: ~16-18GB (可装入 24GB 消费级 GPU)
- **启用采样获取创造性输出**: 想要更丰富的描述,请切换到 `do_sample: true`、`temperature: 0.7`、`top_p: 0.9`。
- **图像分辨率**: 动态分辨率意味着输入越大视觉 token 越多,高分辨率图像的延迟与显存都会成比例上升。
- **替代模型**:
  - `Qwen/Qwen2.5-VL-3B-Instruct` — 小型、快速
  - `Qwen/Qwen2.5-VL-7B-Instruct` — 平衡
  - `Qwen/Qwen2.5-VL-72B-Instruct` — 旗舰 (需要多卡)

## 故障排查

- **内存不足**: 启用 8-bit 或 4-bit 量化,或改用更小的 Qwen VL (`Qwen/Qwen2.5-VL-7B-Instruct`)。
- **推理慢**: 27B 下 CPU 推理不现实,请使用 CUDA GPU;fp16 下使用 2 卡张量并行可提速。
- **回答被截断**: 增大 `max_output_length` (默认 512)。
- **下载失败**: 55GB 下载量较大 — 请确认磁盘空间与网络稳定,必要时使用 HuggingFace 镜像或 `huggingface-cli download`。
