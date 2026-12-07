# BiRefNet (ONNX) 图像背景移除示例

此示例演示如何使用 BiRefNet ONNX 背景移除模型配合 model-compose 的 `image-background-removal` 任务（`custom` driver、`family: birefnet`）。驱动程序通过 `onnxruntime` 直接加载 ONNX 导出模型 — 无需 torch wheel。

## 概述

1. **ONNX 硬件加速**：通过 `onnxruntime` 运行 BiRefNet，并自动选择 CoreML / CUDA / DirectML / CPU provider
2. **不依赖 torch**：`birefnet` family driver 仅安装 `onnxruntime` + `numpy`，避免 HuggingFace driver 引入的完整 PyTorch 栈
3. **自动推断输入尺寸**：驱动程序从 ONNX 图中读取固定输入形状（例如 onnx-community Lite 导出为 512×512），因此 Lite 和 HR-matting 导出共用同一驱动程序
4. **无外部 API**：首次模型下载后完全离线
5. **标准预处理**：ImageNet 均值/标准差归一化与 sigmoid 激活由驱动程序完成

## 与 HuggingFace Driver 的比较

| 项目 | `driver: custom, family: birefnet`（本示例） | `driver: huggingface` |
|---|---|---|
| 运行时 | 仅 onnxruntime | transformers + torch + torchvision |
| 安装体积 | 小（~onnxruntime + numpy） | 大（~torch + transformers + timm + kornia） |
| 模型来源 | 预构建的 `.onnx` 文件 | 完整的 HuggingFace 快照（.safetensors + Python 代码） |
| 硬件加速 | CoreML / CUDA / DirectML（通过 onnxruntime EP） | CUDA / MPS / CPU（通过 torch） |

在无需 PyTorch 的精简服务器部署场景选择 `custom` family；已有基于 torch 的技术栈时选择 `huggingface`。

## 准备

### 前提条件

- model-compose 已安装并在 PATH 中可用
- BiRefNet 推理需要足够的 RAM（推荐 8GB+）
- 适合你平台的 `onnxruntime` wheel（自动管理）

### 环境配置

进入示例目录：
```bash
cd examples/model-tasks/image-background-removal/birefnet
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

- **类型**：使用 `image-background-removal` 任务、`custom` driver、`birefnet` family 的 Model 组件
- **模型**：`onnx-community/BiRefNet_lite-ONNX`（`onnx/model.onnx` ~224 MB fp32 或 `onnx/model_fp16.onnx` ~115 MB fp16）
- **基础模型**：`ZhengPeng7/BiRefNet_lite`（MIT）— Bilateral Reference U-Net
- **预处理**：按 ONNX 图的固定方形输入尺寸（此导出为 512×512）用 BILINEAR 重采样，ImageNet 均值/标准差归一化
- **输出格式**：`cutout`（RGBA 透明背景）或 `mask`（单通道灰度）

### 模型变体

| 变体 | 仓库 / 文件 | 输入尺寸 | 备注 |
|---|---|---|---|
| Lite | `onnx-community/BiRefNet_lite-ONNX` · `onnx/model.onnx` | 512×512 | Fast, fp32 |
| Lite fp16 | `onnx-community/BiRefNet_lite-ONNX` · `onnx/model_fp16.onnx` | 512×512 | 权重大小减半；部分 provider 使用 fp16 运算 |

任何具有静态 NCHW 输入 `[1, 3, H, H]` 的 BiRefNet ONNX 导出都可以工作 — 驱动程序从图中读取 `H`。

## Apple Silicon

`device: auto` 时会自动选择 CoreML provider。如果特定 BiRefNet 导出触发 CoreML 运行时错误，请显式回退到 CPU：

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
