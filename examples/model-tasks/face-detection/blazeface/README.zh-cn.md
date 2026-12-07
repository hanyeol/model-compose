# Face Detection 模型任务示例

本示例演示如何通过 model-compose 内置的 `face-detection` 任务，使用 MediaPipe BlazeFace 在图像中检测人脸，提供快速的端侧人脸检测以及可选 6 点关键点。

## 概述

本工作流提供如下本地人脸检测能力：

1. **本地人脸检测模型**：在本地运行 Google MediaPipe BlazeFace（short-range），无需调用外部 API
2. **边界框**：为每张人脸返回轴对齐边界框及检测分数
3. **可选关键点**：按需返回 6 点人脸关键点（双眼、鼻尖、嘴部、双耳珠点）
4. **快速端侧推理**：针对 CPU 优化，适合常规硬件上的实时流水线
5. **自动模型管理**：首次运行时下载 `blaze_face_short_range.tflite` 任务文件并复用缓存

## 准备工作

### 前置条件

- 已安装 model-compose 并可从 PATH 中直接调用
- 运行 MediaPipe 所需的充足系统资源（建议 4GB+ 内存）
- 包含 `mediapipe` 与 `Pillow` 的 Python 环境（首次运行自动安装）

### 模型准备

`blaze_face_short_range.tflite` 文件在首次运行时自动从 Google MediaPipe 模型库下载并缓存到 `~/.cache/mindor/models/mediapipe/`，无需手动准备。

如需使用已下载的本地副本，请取消 `model-compose.yml` 中 `model:` 块的注释，并将 `path` 指向本地文件。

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
   - 上传 `image` 文件，按需切换 `return_landmarks`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "return_landmarks": true}'
   ```

## 组件细节

### 人脸检测模型组件
- **类型**：`face-detection` 任务的 Model 组件
- **系列**：`blazeface`
- **模型**：`blaze_face_short_range.tflite`（首次运行自动下载）
- **特性**：
  - 针对相机 2 m 内人脸优化的 short-range BlazeFace 检测器
  - 每张脸可选的 6 点关键点
  - 低时延、CPU 友好的推理
  - 串行执行（`max_concurrent_count: 1`）以限制内存占用

### 模型信息：BlazeFace short-range (MediaPipe)
- **开发者**：Google MediaPipe
- **类型**：端侧人脸检测
- **关键点**：6 点（右眼、左眼、鼻尖、嘴部、右耳珠、左耳珠）
- **许可证**：Apache 2.0

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `image` | image | 是 | - | 输入图像文件（JPEG、PNG 等） |
| `max_detection_count` | int | 否 | 0 | 返回人脸数上限；0 表示不限 |
| `min_confidence` | float | 否 | 0.5 | 最低检测置信度（0.0 - 1.0） |
| `crop_margin_ratio` | float | 否 | 0.0 | 按边界框大小比例额外扩展返回框 |
| `return_landmarks` | bool | 否 | false | 是否为每张脸返回 6 点关键点 |

#### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `faces` | array | 每张检测到的人脸含 `bounding_box`、`score`，并可选 `landmarks` |
| `width` | int | 分析图像宽度（像素） |
| `height` | int | 分析图像高度（像素） |

## 故障排除

### 常见问题

1. **未检测到人脸**：降低 `min_confidence`；short-range 检测器仅适用于相机 ~2 m 内的人脸
2. **`mediapipe` 导入错误**：确认 Python 3.9+，重新执行 `model-compose up` 以安装依赖
3. **模型下载失败**：确认主机可访问 `storage.googleapis.com`
4. **遗漏小脸**：BlazeFace short-range 面向近距离人脸；远距离请切换 full-range 变体

### 性能优化

- **仅 CPU 足矣**：BlazeFace 面向实时端侧推理设计，无需 GPU
- **图像预处理**：先缩小非常大的图像；长边超过 ~640px 时几乎无收益
- **并发请求**：CPU 核心空闲时可提高 `max_concurrent_count`

## 自定义

### 切换到 Full-Range 检测器

将 `model.url` 指向 full-range 检查点，适用于 ~2 m 以外的人脸：

```yaml
component:
  model:
    provider: local
    url: https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_full_range/float16/1/blaze_face_full_range.tflite
```

## 相关示例

- `face-detection/insightface`：带 5 点关键点与可选性别/年龄的更重检测器
- `hand-detection/blazehand`：同一运行时上的 MediaPipe 手部关键点
- `pose-detection/mediapipe`：同一运行时上的 MediaPipe BlazePose
