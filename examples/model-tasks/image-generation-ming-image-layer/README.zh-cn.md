# 图像生成模型任务示例 (Ming-Image 0.2 Design-Layer)

本示例演示如何通过 model-compose 内建的 image-generation 任务，使用 inclusionAI 的 Ming-Image 0.2 Design-Layer 将设计图像分解为可编辑的 RGBA 图层。

## 概述

Ming-Image 0.2 Design-Layer 是一个专注于**图层分解**的 6B 多模态 Diffusion Transformer：给定合成设计，它将背景和 `num_layers` 个前景图层提取为独立的 RGBA 图像，可直接用于动画化或重新合成。

它与基础 `inclusionAI/Ming-Image-0.2-Design` 是**不同的检查点**（基础模型处理文生图与图像编辑）。上游通过 `inference_profile.json` capability contract 强制执行这种拆分。如需文生图或图像编辑，请参考配套示例 [image-generation-ming-image-design](../image-generation-ming-image-design/)。

与仓库中大部分 text-to-image 模型不同，Ming-Image **不是** diffusers pipeline — 它是从上游仓库模块的打包副本加载的自定义 `Bailing-MM2` 模型。

## 准备

### 先决条件

- model-compose 已安装并在 PATH 中可用。
- 支持 CUDA 的 GPU。上游发布针对 bfloat16 下单张 80 GB GPU；较小的显卡可降至 512×512 / 1024×1024 或启用 `cpu_offload: true`。
- 6B 检查点所需的磁盘空间（bfloat16 约 12 GB，加上 processor 资源）。
- 可安装 `torch`、`transformers (>= 4.49)`、`accelerate` 的 Python 环境 — 首次运行会自动安装到隔离的 virtualenv 中。

### 为什么使用隔离运行时

Ming-Image 自带仓库代码的建模文件（`modeling_bailingmm2.py`、`processing_bailingmm2.py` 等），没有打包元数据，也没有固定到特定 transformers 版本。driver 将这些文件打包并把所需的 transformers / diffusers pin 追加到此 component 的 setup requirements，专用 `virtualenv` 则防止这些 pin 遮蔽控制器的 transformers 安装，或与同一 compose 文件中其他模型 component 产生冲突。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/image-generation-ming-image-layer
   ```
2. （可选）通过调用时将 `width` / `height` 降至 512×512，或在 `model-compose.yml` 中设置 `cpu_offload: true`，以降低峰值 VRAM。

## 如何运行

1. **启动服务:**
   ```bash
   model-compose up
   ```
   > 首次启动会创建 virtualenv、安装依赖并下载约 12 GB 权重。请预留几分钟等待控制器就绪。

2. **执行 workflow:**

   **API — 图层分解:**
   ```bash
   # 返回从前到后排列的恰好 `num_layers` 个 RGBA 图层。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "output_only=true" \
     -F "input[prompt]=分解为背景、产品和排版图层" \
     -F "input[image]=@/path/to/design.png" \
     -F "input[num_layers]=4"
   ```

   **Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 填写表单并点击 "Run Workflow"。

## 配置参考

### Component 字段

| 字段                  | 说明                                                                | 默认值                                        |
|-----------------------|---------------------------------------------------------------------|----------------------------------------------|
| `task`                | 必须为 `image-generation`。                                          | —                                            |
| `driver`              | 必须为 `custom`。                                                    | —                                            |
| `family`              | 必须为 `ming-image`。                                                | —                                            |
| `preset`              | 本示例须为 `layer`（选择 `layer_decompose` 检查点）。                | `design`                                     |
| `model`               | 可选的检查点覆盖；省略时由 `preset` 自动解析。                       | `inclusionAI/Ming-Image-0.2-Design-Layer`    |
| `device`              | 计算设备。强烈建议 `cuda`。                                          | `auto`                                       |
| `attn_implementation` | `eager` (默认)、`sdpa` 或 `flash_attention_2`。                      | `eager`                                      |
| `cpu_offload`         | 将子模块分散到 GPU 和 CPU，以适配单 GPU 主机。                       | `false`                                      |

### Action 字段

| 字段                      | 说明                                                                | 默认值  |
|---------------------------|---------------------------------------------------------------------|---------|
| `prompt`                  | 可选文本提示（上游对常规分解接受空 prompt）。                       | —       |
| `image`                   | 参考设计图像（必填）。                                               | —       |
| `width` / `height`        | 输出分辨率。                                                         | `1024`  |
| `seed`                    | 随机 seed；未设置时每次调用产生新样本。                             | (无)    |
| `batch_size`              | 输入为列表/流时每批 prompt 数。                                     | `1`     |
| `params.inference_steps`  | 去噪步数。                                                           | `12`    |
| `params.guidance_scale`   | Classifier-free guidance scale (Design-Layer 检查点以 2.0 蒸馏)。   | `2.0`   |
| `params.num_layers`       | 返回的 RGBA 图层数（从前到后）。                                     | `4`     |

## 备注

- **输出形态**: workflow 返回从前到后排列的恰好 `num_layers` 个 RGBA 图层。上游模型内部会额外生成一张 composite preview 帧，但 driver 会丢弃它以匹配上游 CLI 的行为。
- **检查点 profile**: driver 启动时加载 `inference_profile.json`；若在此传入 `generation_edit` 检查点，则在首次 `model.generate` 调用时以 `layer-decompose requires a layer_decompose checkpoint` 错误直接失败。
- **许可**: Ming-Image 0.2 Design-Layer 以 MIT 许可发布。详见 https://huggingface.co/inclusionAI/Ming-Image-0.2-Design-Layer 的模型卡。
- **多语言 prompt**: Bailing-MM2 骨干原生处理中文、英文和韩文 prompt。

## 关闭

```bash
model-compose down
```
