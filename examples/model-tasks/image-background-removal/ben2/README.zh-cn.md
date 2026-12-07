# BEN2 (ONNX) 图像背景移除示例

此示例演示如何使用 BEN2 ONNX 背景移除模型配合 model-compose 的 `image-background-removal` 任务（`custom` driver、`family: ben2`）。驱动程序通过 `onnxruntime` 直接加载 ONNX 导出模型 — 无需 torch wheel。

## 概述

1. **ONNX 硬件加速**：通过 `onnxruntime` 运行 BEN2，并自动选择 CoreML / CUDA / DirectML / CPU provider
2. **不依赖 torch**：`ben2` family driver 仅安装 `onnxruntime` + `numpy`
3. **自动推断输入尺寸 + dtype**：驱动程序从 ONNX 图中读取固定输入形状和数据类型，因此 fp16（默认 onnx-community 导出）与 fp32 自定义导出都可工作
4. **min/max alpha 重缩放**：BEN2 的输出未归一化；驱动程序对每张图的 mask 进行 min/max 缩放，使最暗像素为 0、最亮像素为 1
5. **无外部 API**：首次模型下载后完全离线

## BEN2 vs BiRefNet 选择

| 项目 | BEN2 | BiRefNet |
|---|---|---|
| 主要优势 | 肖像、人物、通用抠图 | Dichotomous 显著物体掩码 |
| 速度 | 快速（1024 fp16） | 取决于导出（512/1024/2048） |
| 头发/毛发边缘质量 | 良好 | 优秀（存在 matting-grade 变体） |
| 导出大小 | ~220 MB fp16 | ~115 MB fp16 / ~224 MB fp32 (Lite) |

人物/产品照片优先尝试 BEN2；需要更精细的头发/毛发边缘时切换到 `family: birefnet`。

## 准备

### 前提条件
- model-compose 已安装并在 PATH 中可用
- BEN2 推理需要足够的 RAM（推荐 8GB+）
- 适合你平台的 `onnxruntime` wheel（自动管理）

### 环境配置

进入示例目录：
```bash
cd examples/model-tasks/image-background-removal/ben2
```

无需额外环境配置 — 首次运行时模型和依赖项会自动管理。

## 运行方式

```bash
model-compose up
```

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "image=@/path/to/your/input-image.jpg" \
  -F "format=cutout"
```

Web UI：http://localhost:8081

## 组件详情

- **类型**：使用 `image-background-removal` 任务、`custom` driver、`ben2` family 的 Model 组件
- **模型**：`onnx-community/BEN2-ONNX`（`onnx/model_fp16.onnx`，~220 MB fp16）
- **基础模型**：`PramaLLC/BEN2`（Apache-2.0）— Background Erase Network 2
- **预处理**：按 ONNX 图的固定方形输入尺寸（此导出为 1024×1024）用 LANCZOS 重采样，ImageNet 均值/标准差归一化
- **输出格式**：`cutout`（RGBA 透明背景）或 `mask`（单通道灰度）

## Apple Silicon

`device: auto` 时自动选择 CoreML provider。若 fp16 导出触发 CoreML 问题，请回退到 CPU：

```yaml
component:
  ...
  device: cpu
```

## 输出格式

| 格式 | 行为 |
|---|---|
| `cutout`（默认） | 由输入 RGB 加预测的 alpha matte 构成的 RGBA 图像 |
| `mask` | alpha matte 的单通道灰度图像，调整为输入尺寸 |
