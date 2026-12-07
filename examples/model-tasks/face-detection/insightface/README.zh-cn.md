# Face Detection 模型任务示例

本示例演示如何通过 model-compose 内置的 `face-detection` 任务，使用 InsightFace 在图像中检测人脸，提供离线人脸检测以及可选的 5 点关键点与性别/年龄预测。

## 概述

本工作流提供如下本地人脸检测能力：

1. **本地人脸检测模型**：在本地运行 InsightFace 的 `antelopev2` 模型包，无需调用外部 API
2. **边界框**：为每张人脸返回轴对齐的边界框及检测分数
3. **可选关键点**：按需返回 5 点人脸关键点（双眼、鼻尖、嘴角）
4. **可选性别/年龄**：按需返回性别与年龄估计（模型包自带相关子模型）
5. **自动模型管理**：首次运行时下载 `antelopev2` 包，后续复用缓存

## 准备工作

### 前置条件

- 已安装 model-compose 并可从 PATH 中直接调用
- 运行 onnxruntime 所需的充足系统资源（建议 4GB+ 内存）
- 包含 `insightface`、`opencv-python` 与 `onnxruntime` 的 Python 环境（首次运行自动安装）

### 模型准备

`antelopev2` 包在首次运行时会自动从 InsightFace GitHub Release 下载，并缓存到 `~/.cache/mindor/models/insightface/antelopev2/`。包内包含：

```
antelopev2/
├── 1k3d68.onnx
├── 2d106det.onnx
├── genderage.onnx
├── glintr100.onnx
└── scrfd_10g_bnkps.onnx
```

如要改用已下载的本地副本，请取消 `model-compose.yml` 中 `model:` 块的注释，并将 `path` 指向本地目录。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "return_landmarks": true}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `image` 文件，按需切换 `return_landmarks` / `return_gender_age`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "return_landmarks": true}'
   ```

## 组件细节

### 人脸检测模型组件
- **类型**：`face-detection` 任务的 Model 组件
- **系列**：`insightface`
- **模型**：`antelopev2` 包（首次运行自动下载）
- **特性**：
  - 带 5 点关键点的 SCRFD-10G 检测器
  - 通过 `genderage.onnx` 进行可选性别/年龄估计
  - 基于 onnxruntime 的 CPU/GPU 推理
  - 串行执行（`max_concurrent_count: 1`）以限制 GPU 显存占用

### 模型信息：antelopev2 (InsightFace)
- **提供方**：InsightFace
- **检测器**：SCRFD-10G (`scrfd_10g_bnkps.onnx`)
- **关键点**：5 点（双眼、鼻尖、两侧嘴角）
- **许可证**：仅限非商业研究用途

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `image` | image | 是 | - | 输入图像文件（JPEG、PNG 等） |
| `max_detection_count` | int | 否 | 0 | 返回人脸数量上限；0 表示不限 |
| `min_confidence` | float | 否 | 0.5 | 最低检测置信度（0.0 - 1.0） |
| `crop_margin_ratio` | float | 否 | 0.0 | 按边界框大小比例额外扩展返回框 |
| `return_landmarks` | bool | 否 | false | 是否为每张脸返回 5 点关键点 |
| `return_gender_age` | bool | 否 | false | 是否为每张脸返回性别（`"male"`/`"female"`）与整数年龄 |

#### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `faces` | array | 每张检测到的人脸含 `bounding_box`、`score`，并可选 `landmarks` / `gender` / `age` |
| `width` | int | 分析图像的宽度（像素） |
| `height` | int | 分析图像的高度（像素） |

## 故障排除

### 常见问题

1. **未检测到人脸**：降低 `min_confidence`，或确认对象在画面中清晰可见
2. **找不到模型文件**：首次运行会自动下载；请确认可访问 `github.com/deepinsight/insightface/releases`
3. **onnxruntime 安装失败**：部分平台需显式安装 `onnxruntime-gpu` 或 `onnxruntime-silicon`
4. **首次运行较慢**：模型加载需几秒钟 —— 之后的推理会变快

### 性能优化

- **GPU**：安装 `onnxruntime-gpu`（CUDA）或 `onnxruntime-silicon`（Apple）以加速推理
- **检测尺寸**：加大 `detection_size` 可提升小脸召回率，但会增加耗时
- **并发请求**：仅在 GPU 显存允许时才提高 `max_concurrent_count`

## 相关示例

- `face-detection/mediapipe`：带 6 点关键点的轻量端侧检测器
- `face-embedding/insightface`：使用同一模型包提取身份嵌入
- `face-tracking/insightface`：在视频帧间追踪并聚类身份
