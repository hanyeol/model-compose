# Face Emotion Classification (HSEmotion) 示例

此示例演示如何使用 HSEmotion ONNX 模型（基于 AffectNet-8 训练的 EfficientNet-B0）对人脸裁剪图的主要表情进行分类。通过 model-compose 的 `face-emotion-classification` 任务（`custom` driver、`family: hsemotion`）暴露。

## 概述

1. **ONNX 硬件加速**：通过 `onnxruntime` 运行 HSEmotion，并自动选择 CoreML / CUDA / DirectML / CPU provider
2. **不依赖 torch**：`hsemotion` family driver 仅安装 `onnxruntime` + `numpy`
3. **AffectNet-8 标签**：Anger、Contempt、Disgust、Fear、Happiness、Neutral、Sadness、Surprise — 驱动程序将索引顺序映射到标签
4. **单文件下载**：ONNX 文件从 HSEmotion 作者的 GitHub 仓库下载一次并缓存到模型缓存目录
5. **softmax 由驱动程序应用**：ONNX 图输出原始 logits；驱动程序应用 softmax 生成概率

## 输入要求

HSEmotion 需要**紧密裁剪的人脸**（原生输入为 224×224，但驱动程序会自动调整大小）。如需处理整个场景，请先连接 face-detection 组件，再将每个检测到的裁剪图输入本组件。

## 准备

### 前提条件

- model-compose 已安装并在 PATH 中可用
- 运行 EfficientNet-B0 所需的内存（模型本身约 16 MB）
- 适合你平台的 `onnxruntime` wheel（自动管理）

### 环境配置

进入示例目录：
```bash
cd examples/model-tasks/face-emotion-classification/hsemotion
```

首次运行将按 YAML 配置将 `enet_b0_8_best_afew.onnx`（~16 MB）下载到 `./models/` — 无需额外设置。

## 运行方式

```bash
model-compose up
```

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "image=@/path/to/your/face-crop.jpg"
```

Web UI：http://localhost:8081

## 组件详情

- **类型**：使用 `face-emotion-classification` 任务、`custom` driver、`hsemotion` family 的 Model 组件
- **模型**：`enet_b0_8_best_afew.onnx`（HSEmotion EfficientNet-B0，AFEW/AffectNet-8），约 16 MB
- **来源**：https://github.com/HSE-asavchenko/face-emotion-recognition（Apache-2.0）
- **输入**：224×224 BILINEAR 重采样的人脸裁剪 + ImageNet 均值/标准差归一化
- **输出**：AffectNet-8 label + label_id；当 `return_probabilities: true` 时附带每类概率

## 输出格式

```json
{
  "label": "Happiness",
  "label_id": 4,
  "probabilities": [0.01, 0.02, 0.00, 0.01, 0.92, 0.02, 0.01, 0.01]
}
```

| 字段 | 类型 | 描述 |
|---|---|---|
| `label` | string | AffectNet-8 之一：Anger / Contempt / Disgust / Fear / Happiness / Neutral / Sadness / Surprise |
| `label_id` | int | AffectNet-8 标签列表的索引（0..7） |
| `probabilities` | number[8] | 与标签列表对齐的 softmax 概率；仅当 `return_probabilities: true` 时存在 |

## 故障排除

- **模型下载失败**：确认主机可访问 GitHub。raw 资源 URL 需要 `?raw=true` 才能解析为二进制文件。
- **整场景准确率低**：先链接 face detector。HSEmotion 假设紧密裁剪的人脸。
- **CPU 占用高**：检查模型加载时 debug 日志的 `HSEmotion providers: ...`，验证已选择 CoreML / CUDA provider。
