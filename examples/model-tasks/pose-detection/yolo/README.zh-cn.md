# Pose Detection 模型任务示例

本示例演示如何通过 model-compose 内置的 `pose-detection` 任务，使用 Ultralytics YOLO 姿态模型从图像中检测人体关键点，以普适的 COCO 17 点规范快速完成多人姿态分析。

## 概述

本工作流提供如下本地姿态检测能力：

1. **本地姿态模型**：在本地运行 Ultralytics YOLO 姿态检查点，无需调用外部 API
2. **COCO 17 点关键点**：每个人返回鼻、眼、耳、肩、肘、腕、髋、膝、踝
3. **多人检测**：针对同一画面内多人场景优化
4. **边界框与分数**：每个姿态返回模型自身给出的边界框与检测分数
5. **可选骨架图**：可按姿态渲染骨架图（自然 17 点布局或 OpenPose BODY_18，可直接用于 ControlNet）
6. **自动模型管理**：首次运行时自动下载 `yolo11n-pose.pt` 并缓存到 `~/.cache/mindor/models/ultralytics/`

## 准备工作

### 前置条件

- 已安装 model-compose 并可从 PATH 中直接调用
- 运行 Ultralytics / PyTorch 所需的充足系统资源（建议 4GB+ 内存）
- 包含 `ultralytics`、`torch` 与 `Pillow` 的 Python 环境（首次运行自动安装）

### 模型准备

`yolo11n-pose.pt` 在首次运行时自动从 Ultralytics v8.3.0 Release 资产下载并缓存到 `~/.cache/mindor/models/ultralytics/`，无需手动准备。

如需使用其他检查点，将 `model.path` / `model.url` 指向其他 YOLO 姿态权重即可（参见下文"选择其他检查点"）。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 基础多人姿态检测
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "max_detection_count": 5}'

   # 渲染 OpenPose 风格骨架图
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "return_skeleton_image": true, "skeleton_format": "openpose"}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传图像文件
   - 按需调整 `max_detection_count`、`min_confidence`，并切换 `return_skeleton_image` 与 `skeleton_format`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "max_detection_count": 5}'
   ```

## 组件细节

### 姿态检测模型组件
- **类型**：`pose-detection` 任务的 Model 组件
- **系列**：`yolo`
- **模型**：`yolo11n-pose.pt`（首次运行自动下载）
- **特性**：
  - 针对密集场景优化的多人检测
  - 每个姿态 17 个 COCO 关键点
  - 模型自带的边界框与检测分数
  - 可选骨架图渲染（17 点自然布局或 OpenPose BODY_18）
  - 串行执行（`max_concurrent_count: 1`）以限制 GPU 显存

### 模型信息：YOLO11-Pose (Ultralytics)
- **开发者**：Ultralytics
- **类型**：单阶段多人姿态检测
- **关键点**：17 COCO（鼻、眼、耳、肩、肘、腕、髋、膝、踝）
- **不提供 3D 或分割**：YOLO 姿态只输出 2D 关键点与边界框
- **许可证**：AGPL-3.0（Ultralytics 另有商业授权）

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `image` | image | 是 | - | 输入图像文件（JPEG、PNG 等） |
| `max_detection_count` | int | 否 | 5 | 每张图像最多检测的姿态数 |
| `min_confidence` | float | 否 | 0.5 | 最低姿态检测置信度（0.0 - 1.0） |
| `return_skeleton_image` | bool | 否 | false | 是否按姿态在黑色画布上渲染骨架图 |
| `skeleton_format` | string | 否 | `natural` | 骨架布局：`natural`（17 点）或 `openpose`（BODY_18，ControlNet 可直接使用） |

注意：YOLO 系列不支持 `return_keypoints_3d` 与 `return_segmentation_mask`。

#### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `result.poses` | array | 检测到的姿态；每个姿态含 `bounding_box`、`score`，默认含 `keypoints`，按需含 `skeleton_image` |
| `result.width` | int | 分析图像宽度（像素） |
| `result.height` | int | 分析图像高度（像素） |

每个姿态条目：
- `bounding_box`：像素坐标的 `{x, y, width, height}`（由检测器提供）
- `score`：检测置信度
- `keypoints`：17 项 — `x`、`y`（像素）与 `visibility`
- `skeleton_image` *（可选）*：黑色画布上的 PNG 骨架图（布局由 `skeleton_format` 决定）

## 故障排除

### 常见问题

1. **模型下载失败**：确认可访问 `github.com/ultralytics/assets/releases`
2. **`ultralytics` 导入错误**：重新执行 `model-compose up` 以安装依赖
3. **未检测到姿态**：降低 `min_confidence`，或确认画面中至少有一人可见
4. **小人物关键点精度低**：换用更大的变体 —— `yolo11s-pose.pt`、`yolo11m-pose.pt` 或 `yolo11x-pose.pt`

### 性能优化

- **模型选择**：追求速度用 `yolo11n-pose`，追求精度用 `yolo11x-pose`
- **图像预处理**：Ultralytics 会自动缩放，无需手动缩小
- **GPU**：安装支持 CUDA 的 `torch` 可显著加速

## 自定义

### 选择其他检查点

将 `model.path` / `model.url` 指向任一 Ultralytics YOLO 姿态权重：

```yaml
component:
  model:
    provider: local
    path: yolo11x-pose.pt
    url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11x-pose.pt
```

可用规格（精度↑、速度↓）：`yolo11n-pose`、`yolo11s-pose`、`yolo11m-pose`、`yolo11l-pose`、`yolo11x-pose`。旧版 `yolov8*-pose` 系列同样可用。

### YOLO 与 BlazePose 的选择

- 同一画面内有**多人**时 —— YOLO 针对多实例检测优化
- 下游模型偏好普适的 **COCO 17 点**规范
- 不需要 3D 关键点或分割掩码

若需单人场景下的 33 点 BlazePose（可选 3D 关键点与分割掩码），请参考 `pose-detection/mediapipe` 示例。

## 相关示例

- `pose-detection/mediapipe`：带 33 点关键点与可选 3D/分割的 MediaPipe BlazePose
- `object-detection/yolo`：同一 Ultralytics 骨干的通用目标检测
