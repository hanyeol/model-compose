# Face Embedding 模型任务示例

本示例演示如何通过 model-compose 内置的 `face-embedding` 任务，使用 FaceNet（Inception-ResNet-v1）提取人脸身份嵌入，为身份验证、聚类与相似度检索提供可直接使用的离线人脸向量。

## 概述

本工作流提供如下本地人脸嵌入提取：

1. **本地人脸嵌入模型**：在本地运行 `facenet-pytorch` 的 `InceptionResnetV1`，无需调用外部 API
2. **身份向量**：对图像中的主要人脸输出 512 维 L2 归一化嵌入
3. **MTCNN 对齐**：使用 MTCNN 进行人脸检测与对齐后送入嵌入网络
4. **下游友好**：输出嵌入可直接用于向量数据库或相似度度量（余弦、L2）
5. **自动模型管理**：首次运行时下载 VGGFace2 预训练权重并缓存

## 准备工作

### 前置条件

- 已安装 model-compose 并可从 PATH 中直接调用
- 可用的 PyTorch 安装（CPU 或 GPU）
- 包含 `facenet-pytorch`、`torch` 与 `Pillow` 的 Python 环境（首次运行自动安装）
- 首次运行需联网以一次性下载权重

### 模型准备

`facenet-pytorch` 会在首次运行时下载 `vggface2` 预训练权重，并缓存到用户 torch hub 目录（`~/.cache/torch/checkpoints/`）。无需手动准备。

如需切换预训练语料，可在组件块中设置 `version: casia-webface`。可选值为 `vggface2`（默认）与 `casia-webface`。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.jpg" \
     -F 'input={"face_image": "@face"}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传含有人脸的 `face_image`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"face_image": "/path/to/face.jpg"}'
   ```

## 组件细节

### 人脸嵌入模型组件
- **类型**：`face-embedding` 任务的 Model 组件
- **系列**：`facenet`
- **预训练**：`vggface2`
- **特性**：
  - 嵌入前通过 MTCNN 进行人脸检测与对齐
  - 输入分辨率 160×160，输出 512 维身份嵌入
  - 默认启用 L2 归一化
  - 串行执行（`max_concurrent_count: 1`）以限制 GPU 显存

### 模型信息：FaceNet (Inception-ResNet-v1)
- **开发者**：`facenet-pytorch` (Tim Esler) —— 原版 FaceNet 的 PyTorch 移植
- **骨干**：Inception-ResNet-v1
- **预训练语料**：VGGFace2（默认）或 CASIA-WebFace
- **嵌入维度**：512
- **公开 LFW 准确率**：约 99.65%（VGGFace2）
- **许可证**：MIT

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `face_image` | image | 是 | - | 至少包含一张人脸的输入图像 |
| `normalize_embeddings` | bool | 否 | true | 是否对输出嵌入进行 L2 归一化 |

#### 组件级参数

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `version` | string | `vggface2` | 预训练语料：`vggface2` 或 `casia-webface` |
| `params.image_size` | int | 160 | FaceNet 的方形输入边长（像素） |
| `params.prewhiten` | bool | true | 嵌入前是否 prewhiten |
| `params.detection_threshold` | tuple(float, float, float) | (0.6, 0.7, 0.7) | MTCNN 阈值（P-Net / R-Net / O-Net） |
| `params.scale_factor` | float | 0.709 | MTCNN 图像金字塔缩放因子 |

#### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json (number[]) | 主要人脸的 512 维身份嵌入向量 |

## 故障排除

### 常见问题

1. **`facenet-pytorch` 安装失败**：请先安装匹配的 `torch`（CPU/CUDA），再让 pip 拉取 `facenet-pytorch`
2. **未检测到人脸**：降低 `params.detection_threshold` 的首个阈值（例如 0.5），或确认对象清晰可见
3. **权重下载失败**：确认可访问 `github.com/timesler/facenet-pytorch/releases`
4. **CUDA 显存不足**：不支持降低 `params.image_size`；请降低并发（保持 `max_concurrent_count: 1`）

### 相似度阈值

因嵌入为 L2 归一化向量，相似度即点积：

```python
import numpy as np

def cosine_similarity(a, b):
    return float(np.dot(a, b))
```

VGGFace2 预训练嵌入的常用阈值：

- `> 0.70`：同一人（高置信度）
- `0.50 – 0.70`：同一人（中置信度）
- `< 0.50`：不同人

## 相关示例

- `face-embedding/insightface`：基于 onnxruntime 的 ArcFace 嵌入
- `face-embedding/dlib`：轻量级 dlib ResNet-29，128 维嵌入
