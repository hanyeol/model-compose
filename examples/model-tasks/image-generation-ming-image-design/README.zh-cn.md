# 图像生成模型任务示例 (Ming-Image 0.2 Design)

本示例演示如何通过 model-compose 内建的 image-generation 任务，使用 inclusionAI 的 Ming-Image 0.2 Design 对高分辨率设计图像进行生成、编辑与分层分解。

## 概述

Ming-Image 0.2 Design 是一个 6B 多模态 Diffusion Transformer，专注于视觉设计 — 电商主视觉、UI 草图、空间渲染和网页布局。单一检查点提供三种生成模式，本示例将每种模式分别映射到独立的 workflow：

1. **文生图 (`generate`)**: 从自然语言提示生成 2K 级设计图像。检查点以 2048×2048 为生产默认值，1024×1024 适合快速迭代。
2. **图像编辑 (`edit`)**: 基于参考图像和指令提示重写现有设计。
3. **分层分解 (`decompose`)**: 将设计分解为底图 + `num_layers` 个提取出的图层，便于下游工具独立进行动画化或重新合成。

与仓库中大部分 text-to-image 模型不同，Ming-Image **不是** diffusers pipeline — 它是通过 `trust_remote_code=True` 加载的自定义 `Bailing-MM2` 模型。

## 准备

### 先决条件

- model-compose 已安装并在 PATH 中可用。
- 支持 CUDA 的 GPU。上游发布针对 bfloat16 下 2048×2048 默认 workflow 验证了单张 80 GB GPU；较小的显卡可降至 1024×1024 或启用 `cpu_offload: true`。
- 6B 检查点所需的磁盘空间（bfloat16 约 12 GB，加上 processor 资源）。
- 可安装 `torch`、`transformers (>= 4.49)`、`accelerate` 的 Python 环境 — 首次运行会自动安装到隔离的 virtualenv 中。

### 为什么使用隔离运行时

Ming-Image 自带仓库代码的建模文件（`modeling_bailingmm2.py`、`processing_bailingmm2.py` 等），通过 `trust_remote_code=True` 加载。这些模块未固定到任何已发布的 transformers 版本。driver 将所需 pin 追加到此 component 的 setup requirements，专用 `virtualenv` 则防止这些 pin 遮蔽控制器的 transformers 安装，或与同一 compose 文件中其他模型 component 产生冲突。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/image-generation-ming-image-design
   ```
2. （可选）通过调用时将 `width` / `height` 降至 1024×1024，或在 `model-compose.yml` 中设置 `cpu_offload: true`，以降低峰值 VRAM。

## 如何运行

1. **启动服务:**
   ```bash
   model-compose up
   ```
   > 首次启动会创建 virtualenv、安装依赖并下载约 12 GB 权重。请预留几分钟等待控制器就绪。

2. **执行 workflow:**

   **API — 文生图 (默认 workflow):**
   ```bash
   # 最小调用 — 2048×2048 落地页主视觉。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "名为 Flow 的生产力应用的落地页, 柔和渐变背景, 流动丝带的主视觉插图"}}' \
     -o output.png

   # 固定 seed 的 1024×1024 快速迭代。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "极简主义运动鞋新品发布电商横幅, 产品侧视图, 粗体排版", "width": 1024, "height": 1024, "seed": 42}}' \
     -o output.png
   ```

   **API — 图像编辑:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/edit/runs \
     -F "output_only=true" \
     -F "input[prompt]=将标题改为 '更快地设计' 并把渐变改为青色/靛蓝" \
     -F "input[image]=@/path/to/original.png" \
     -o edited.png
   ```

   **API — 分层分解:**
   ```bash
   # 返回底图后跟 `num_layers` 个提取的图层。
   curl -X POST http://localhost:8080/api/workflows/decompose/runs \
     -F "output_only=true" \
     -F "input[prompt]=分解为背景、产品和排版图层" \
     -F "input[image]=@/path/to/design.png" \
     -F "input[num_layers]=4"
   ```

   **Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 选择 workflow 选项卡（`generate`、`edit` 或 `decompose`）。
   - 填写表单并点击 "Run Workflow"。

## 配置参考

### Component 字段

| 字段                  | 说明                                                                | 默认值             |
|-----------------------|---------------------------------------------------------------------|--------------------|
| `task`                | 必须为 `image-generation`。                                          | —                  |
| `driver`              | 必须为 `custom`。                                                    | —                  |
| `family`              | 必须为 `ming-image`。                                                | —                  |
| `model`               | 检查点引用 (默认 `inclusionAI/Ming-Image-0.2-Design`)。              | 上游仓库           |
| `device`              | 计算设备。强烈建议 `cuda`。                                          | `auto`             |
| `attn_implementation` | `eager` (默认)、`sdpa` 或 `flash_attention_2`。                      | `eager`            |
| `cpu_offload`         | 将子模块分散到 GPU 和 CPU，以适配单 GPU 主机。                       | `false`            |

### Action 字段

| 字段                      | 说明                                                                | 默认值  |
|---------------------------|---------------------------------------------------------------------|---------|
| `prompt`                  | 文本提示（可为列表/流）。                                           | —       |
| `image`                   | 参考图像（`edit` 与 `decompose` 必填）。                            | —       |
| `width` / `height`        | 输出分辨率。                                                         | `2048`  |
| `num_return_images`       | 每个 prompt 返回的图像数（通过错开 seed 的循环生成）。              | `1`     |
| `seed`                    | 随机 seed；未设置时每次调用产生新样本。                             | (无)    |
| `batch_size`              | 输入为列表/流时每批 prompt 数。                                     | `1`     |
| `params.inference_steps`  | 去噪步数。                                                           | `12`    |
| `params.guidance_scale`   | Classifier-free guidance scale (Design 检查点以 1.0 蒸馏)。         | `1.0`   |
| `params.num_layers`       | *(仅 decompose)* 与底图一起返回的分解图层数。                       | `1`     |

## 备注

- **每次调用一张图**: Ming-Image 对 `generate` / `edit` 每次 `model.generate` 调用生成一张图。请求 `num_return_images > 1` 时 driver 会以错开的 seed（`seed`、`seed+1`、…）循环；每多一张图就多一次完整前向。
- **分层分解输出形态**: `decompose` 返回 `num_layers + 1` 张图 — 第一张是底图合成，其后依次是每个提取出的图层。
- **许可**: Ming-Image 0.2 Design 以 MIT 许可发布。详见 https://huggingface.co/inclusionAI/Ming-Image-0.2-Design 的模型卡。
- **多语言 prompt**: Bailing-MM2 骨干原生处理中文、英文和韩文 prompt。

## 关闭

```bash
model-compose down
```
