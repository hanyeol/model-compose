# Face Tracking 模型任务示例 (YOLO)

本示例通过 model-compose 内置的 `face-tracking` 任务，将 Ultralytics YOLO 人脸检测器与 ByteTrack / BoT-SORT 跟踪器结合，在视频帧之间追踪人脸。按固定间隔从上传的视频中采样帧，运行检测后由 Ultralytics 跟踪器跨帧关联，使每张屏幕上的人脸获得持久的 track ID，最终得到以时间码表示的人员级分段报告。

## 概述

本工作流提供轻量级人脸追踪：

1. **YOLO 人脸检测器**：在本地运行 adetailer 社区的 `face_yolov8n.pt`（约 6 MB）
2. **帧采样**：使用 ffmpeg 按用户指定的间隔从输入视频中提取帧
3. **Ultralytics 跟踪器**：把检测结果交给 ByteTrack（默认）或 BoT-SORT，通过位置与运动关联保持 track ID
4. **分段聚合**：把逐帧时间戳合并为每条轨迹的 `start_time / end_time / duration` 分段
5. **自动模型管理**：首次运行时从 HuggingFace 下载 YOLO 权重并缓存到本地，后续复用

与 InsightFace 版本不同，YOLO 人脸只返回边界框——没有身份嵌入，因此该任务使用空间关联而非余弦聚类，并且无法跨镜头切换或长时间消失后重新识别同一个人。

## 准备

### 前置条件

- 已安装 model-compose 并加入 PATH
- 已安装 ffmpeg 并加入 PATH（用于帧提取）
- 具备运行 YOLO 的足够系统资源（建议 4GB+ 内存）
- 包含 `ultralytics` 和 `torch` 的 Python 环境（首次运行自动安装）

### 模型设置

默认的 `face_yolov8n.pt` 检查点会在首次运行时从 adetailer 的 HuggingFace 仓库自动下载，并缓存到 `~/.cache/mindor/models/ultralytics/`。若要使用已预先下载的副本，取消 `model-compose.yml` 中整段 `model:` 块的注释，并把 `path` 指向本地 `.pt` 文件。

### 环境配置

进入示例目录：

```bash
cd examples/model-tasks/face-tracking/yolo
```

无需其他配置——模型会在首次运行时自动获取。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "clip=@/path/to/video.mp4" \
     -F 'input={"video": "@clip", "frame_interval": 15, "sampled_frame_rate": 2.0}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `video` 文件
   - 根据需要调整 `frame_interval` / `sampled_frame_rate` / `min_confidence` / `tracker`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"video": "/path/to/video.mp4", "frame_interval": 15, "sampled_frame_rate": 2.0}'
   ```

## 组件详情

### Frame Extractor 组件
- **类型**：`video-frame-extractor`
- **驱动**：`ffmpeg`
- **目的**：按固定节奏采样帧并以裸图像流送入跟踪器
- **流式**：开启。每个块被投影到 `image` 字段，长视频不会整段缓冲

### Face Tracking 模型组件
- **类型**：使用 `face-tracking` 任务的 Model 组件
- **系列**：`yolo`（custom 驱动，基于 Ultralytics）
- **模型**：`Bingsu/adetailer/face_yolov8n.pt`（首次运行自动下载）
- **跟踪器**：`bytetrack`（默认）或 `botsort` — 选择 Ultralytics 关联算法
- **特点**：
  - 逐帧检测人脸并以位置/运动关联分配持久的 track ID
  - 以 H:MM:SS.mmm 时间码输出每条轨迹的 `start_time` / `end_time` / `duration`
  - 不提供身份嵌入——schema 仅允许 `return_embedding: false`
  - 串行执行（`max_concurrent_count: 1`）以限制显存占用

### 模型信息：YOLOv8-n Face
- **作者**：Bingsu / adetailer
- **骨干**：YOLOv8-n（约 320 万参数）
- **输出**：人脸边界框与置信度（无关键点、无性别/年龄）
- **权重仓库**：[Bingsu/adetailer](https://huggingface.co/Bingsu/adetailer)
- **许可证**：检查点复用 Ultralytics YOLOv8 权重（AGPL-3.0）。研究与开源项目可在 AGPL 下自由使用；商业使用需获取 Ultralytics 商业许可。

## 工作流详情

### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| `video` | video (file) | 是 | - | 输入视频文件 |
| `frame_interval` | number | 否 | 15 | 提取时每 N 帧采样一次 |
| `sampled_frame_rate` | number | 否 | 2.0 | *采样* 序列的每秒帧数，用于推导逐帧时间戳；应设为 `source_fps / frame_interval` |
| `min_confidence` | number | 否 | 0.5 | 人脸需达到的最低检测置信度（0–1） |
| `detection_size` | number | 否 | 640 | 检测器输入分辨率；图像长边会被缩放到该长度 |
| `iou_threshold` | number | 否 | 0.45 | NMS 使用的 IoU 阈值 |
| `tracker` | string | 否 | `bytetrack` | Ultralytics 跟踪器——`bytetrack` 或 `botsort` |
| `min_frame_count` | number | 否 | 2 | 出现帧数少于该值的轨迹被丢弃 |
| `merge_gap` | number | 否 | 0.5 | 相邻分段间隔小于该秒数时合并 |
| `return_track_image` | boolean | 否 | true | 每个分段附带按检测框裁出的人脸图 |
| `return_detection_image` | boolean | 否 | false | 每帧的检测项附带人脸裁图 |
| `crop_margin_ratio` | number | 否 | 0.2 | 返回裁图的边界框在每边扩展的比例 |

### 输出格式

`report` 是一个 JSON 对象，包含 `tracks`（每个检测到的身份一个条目，附带其分段）和 `frame_count`（分析的采样帧总数）。每个分段包含 `start_time`、`end_time`、`duration` 和 `score`；当 `return_track_image` 开启时附带代表性人脸裁图 `image`。

## 系统要求

### 最低要求
- **内存**：4GB（建议 8GB+）
- **磁盘空间**：YOLOv8-n face 检查点约 10 MB
- **CPU**：现代 x86_64 或 ARM64 处理器
- **互联网**：首次模型下载时需要

### 性能说明
- YOLOv8-n 在 CPU 上明显快于 InsightFace 的 SCRFD
- GPU（CUDA / MPS）显著提升吞吐；CUDA 下使用 `precision: float16` 可将延迟减半
- 首次运行需初始化 Ultralytics 并下载权重；之后的运行更快

## 自定义

### 选择更大的人脸检测器

把 `face_yolov8n.pt` 换成 `face_yolov8s.pt` 或 `face_yolov8m.pt`，以牺牲一些延迟换取对小/远人脸更好的召回。任何 Ultralytics `.pt` 人脸检查点均可工作。

### ByteTrack vs BoT-SORT

- `bytetrack`：更轻量，Ultralytics 默认；纯基于运动/IoU
- `botsort`：加入 ReID-lite 外观线索——对短暂遮挡和近距离交叉更稳健，CPU 开销略高

运行时可通过 `--input '{"tracker": "botsort"}'` 切换。

## 故障排查

### 常见问题

1. **漏检小人脸**：提高 `detection_size`（例如 960），或切换到更大的检查点
2. **同一个人被拆成多条轨迹**：提高 `merge_gap` 以桥接短暂间隔，或切换到 `botsort` 以更好地处理短暂遮挡
3. **未返回轨迹**：降低 `min_confidence`（例如 0.3）或 `min_frame_count`
4. **拒绝 `return_embedding`**：YOLO 人脸只输出边界框。若需要身份向量，请配合使用 `face-embedding` 组件

### 性能优化

- **GPU**：`device: cuda:0` + `precision: float16` 组合能带来最大延迟收益
- **检测尺寸**：把 `detection_size` 降到 416/512 可用召回换速度
- **采样率**：采样 fps 减半，运行时间大致减半

## 相关示例

- `face-tracking/insightface`：具有身份嵌入的跟踪器，可跨镜头重新识别
- `face-embedding`：从静态图像中提取单一身份嵌入
- `face-swap`：把源图像的人脸身份迁移到目标图像
