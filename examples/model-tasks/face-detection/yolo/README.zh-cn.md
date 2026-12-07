# 人脸检测模型任务示例 (YOLO)

本示例演示如何通过 model-compose 内置的 `face-detection` 任务,使用 YOLOv8 人脸检测器在图像中检测人脸,提供快速、轻量且仅返回边界框的人脸检测能力。

## 概述

该工作流提供以下本地人脸检测能力:

1. **本地人脸检测模型**:在本地运行基于 YOLOv8 的人脸检测器(`Bingsu/adetailer` face_yolov8n),无需外部 API
2. **仅返回边界框**:为每个人脸返回轴对齐的边界框和检测得分
3. **不支持关键点/属性**:该家族不输出面部关键点、性别或年龄。如需这些信息,请使用 `face-detection/insightface` 示例
4. **轻量快速**:在仅需边界框检测的场景下,模型体积比 InsightFace 更小,CPU 开销更低
5. **自动模型管理**:首次运行时自动下载权重,后续复用缓存

## 准备

### 先决条件

- 已安装 model-compose 并可在 PATH 中访问
- 具备运行检测器的系统资源(建议:4GB+ 内存)
- 包含 `ultralytics` 与 `opencv-python` 的 Python 环境(首次运行时自动安装)

### 模型设置

默认权重 `Bingsu/adetailer/face_yolov8n.pt` 将在首次运行时自动从 Hugging Face Hub 下载,并缓存到标准的 Hugging Face 缓存目录中。无需手动设置。

如需使用预先下载的权重,请取消 `model-compose.yml` 中 `model:` 块的注释,并将 `path` 指向本地 `.pt` 文件。

## 运行方式

1. **启动服务:**
   ```bash
   model-compose up
   ```

2. **运行工作流:**

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image"}'
   ```

   **使用 Web UI:**
   - 打开 Web UI:http://localhost:8081
   - 上传 `image` 文件,并按需调整 `min_confidence` 或 `max_detection_count`
   - 点击 "Run Workflow" 按钮

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg"}'
   ```

## 组件详情

### 人脸检测模型组件
- **类型**:使用 `face-detection` 任务的 Model 组件
- **家族**:`yolo`(Ultralytics 后端)
- **模型**:`Bingsu/adetailer` face_yolov8n(首次运行时自动下载)
- **特性**:
  - YOLOv8 nano 人脸检测器——体积小、速度快、对 CPU 友好
  - 每个人脸附带置信度得分的边界框
  - 串行执行(`max_concurrent_count: 1`),以限制内存占用
  - 强制 `return_landmarks: false` —— YOLO 人脸检测器不预测关键点

### 模型信息:face_yolov8n (adetailer)
- **提供方**:Hugging Face Hub 上的 `Bingsu/adetailer`
- **检测器**:基于人脸数据训练的 YOLOv8 nano
- **关键点**:不支持
- **许可协议**:请参阅 Hugging Face Hub 上的模型卡

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `image` | image | 是 | - | 输入图像文件(JPEG、PNG 等) |
| `max_detection_count` | int | 否 | 0 | 返回的最大人脸数;0 表示不限 |
| `min_confidence` | float | 否 | 0.5 | 最低检测置信度(0.0 - 1.0) |
| `crop_margin_ratio` | float | 否 | 0.0 | 相对边界框尺寸的额外外扩比例 |
| `detection_size` | int | 否 | 640 | 检测前按长边缩放的尺寸;越大对小脸的召回越好 |
| `iou_threshold` | float | 否 | 0.45 | 非极大值抑制(NMS)的 IoU 阈值 |

#### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `faces` | array | 每个检测到的人脸一个元素,包含 `bounding_box` 与 `score` |
| `width` | int | 所分析图像的像素宽度 |
| `height` | int | 所分析图像的像素高度 |

## 故障排查

### 常见问题

1. **未检测到人脸**:降低 `min_confidence`、增大 `detection_size`,或确认目标清晰可见
2. **找不到权重文件**:首次运行会自动下载,请确认可以访问 `huggingface.co`
3. **ultralytics 安装失败**:确认 Python 版本受支持(3.8+)且 `pip` 已是最新
4. **同一张脸出现重复框**:降低 `iou_threshold` 以执行更强的 NMS

### 性能优化

- **GPU**:在 NVIDIA 硬件上安装支持 CUDA 的 PyTorch 构建以获得更快的推理速度
- **检测尺寸**:缩小 `detection_size`(例如 416)可降低延迟;放大(例如 960)可提高对小脸的召回
- **并发请求**:仅在内存允许时才增加 `max_concurrent_count`

## 相关示例

- `face-detection/insightface`:提供 5 点关键点及可选性别/年龄的更丰富检测器
- `face-detection/mediapipe`:提供 6 点关键点的轻量端上检测器
