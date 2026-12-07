# Pose Tracking 模型任务示例

本示例演示如何通过 model-compose 内置的 `pose-tracking` 任务，使用 YOLOv8-pose 在视频帧之间追踪人体姿态。按固定间隔从上传的视频中采样帧，运行检测 + ByteTrack / BoT-SORT 跟踪器，并进行分组，使每个人跨帧保持稳定的 `track_id`——产出一份人员级分段报告，包含带时间码的分段，以及各分段中得分最高帧的代表性姿态。

## 概述

本工作流提供本地姿态追踪：

1. **本地姿态追踪模型**：在本地运行 Ultralytics YOLOv8-pose，无需外部 API
2. **帧采样**：使用 ffmpeg 按用户指定的间隔从输入视频中提取帧
3. **身份追踪**：使用 YOLO 内置跟踪器（ByteTrack 或 BoT-SORT），使同一个人跨帧保持稳定的 `track_id`
4. **分段**：把逐帧时间戳合并为每个人的 `start_time / end_time / duration` 分段
5. **代表性姿态**：每个分段携带其得分最高帧的关键点（可选的骨架图像）
6. **自动模型管理**：首次运行时把 YOLOv8-pose 检查点下载到 `~/.cache/mindor/models/ultralytics` 并在之后复用

## 准备

### 前置条件

- 已安装 model-compose 并加入 PATH
- 已安装 ffmpeg 并加入 PATH（用于帧提取）
- 具备运行 ultralytics 的足够系统资源（建议 4GB+ 内存）
- 包含 `ultralytics` 和 `lap` 的 Python 环境（首次运行自动安装）

### 为何使用 YOLO 进行追踪

与人脸追踪不同，人体姿态默认没有身份嵌入。本任务改为依赖 YOLO 的内置跟踪器（ByteTrack / BoT-SORT），通过运动 + IoU 关联帧。这意味着：

- 当一个人在帧之间持续可见时，身份稳定性良好
- 长时间遮挡，或人员离开再回到画面中，通常会被分配新的 `track_id`
- 若要跨大间隔拼接轨迹，需要用自备的外观模型做后处理

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/pose-tracking/yolo
   ```

2. 无需额外环境配置——模型与依赖会自动管理。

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
     -F 'input={"video": "@clip", "frame_interval": 5, "sampled_frame_rate": 6.0}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `video` 文件
   - 根据需要调整 `frame_interval` / `sampled_frame_rate` / `tracker` / `min_confidence`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"video": "/path/to/video.mp4", "frame_interval": 5, "sampled_frame_rate": 6.0}'
   ```

## 组件详情

### Frame Extractor 组件
- **类型**：`video-frame-extractor`
- **驱动**：`ffmpeg`
- **目的**：按固定节奏从输入视频采样帧，并以裸图像流送入跟踪器
- **关键参数**：`frame_interval`（1 = 每一帧，5 = 每 5 帧一次，依此类推）
- **流式**：开启。提取器每个 chunk 的形态是 `{image, timestamp, number, ...}`；`output: ${result[].image}` 将每个 chunk 投影为 `image` 字段，下游消费者只看到裸图像流。帧随 ffmpeg 产出流向 pose-tracking，长视频不会整段缓冲。

### Pose Tracking 模型组件
- **类型**：使用 `pose-tracking` 任务的 Model 组件
- **系列**：`yolo`
- **模型**：`yolov8n-pose.pt`（首次运行时从 Ultralytics 发布下载）
- **特点**：
  - 逐帧检测姿态，并为每个检测通过 ByteTrack / BoT-SORT 分配 tracker id
  - 把同 id 检测聚合为每条轨迹的分段（`start_time / end_time / duration`），以 H:MM:SS.mmm 时间码形式输出
  - 以 COCO 17-point（natural）或 OpenPose BODY_18（ControlNet-ready）布局输出关键点（通过 `skeleton_format` 选择），外加可选的渲染骨架图
  - 串行执行（`max_concurrent_count: 1`）以限制显存占用并保持跟踪器状态一致

### 模型信息：YOLOv8-pose (Ultralytics)
- **开发者**：Ultralytics
- **任务**：多人姿态估计
- **关键点**：17（COCO 布局）
- **跟踪器**：通过 ultralytics `.track()` API 使用 ByteTrack（默认）或 BoT-SORT
- **许可证**：AGPL-3.0

## 工作流详情

### 默认工作流

**描述**：从上传的视频采样帧，运行姿态追踪，返回人员级分段。

#### 任务流

```mermaid
graph TD
    Input((Input<br/>video)) --> J1

    %% Jobs
    J1((frames<br/>job)) --> C1[Frame Extractor<br/>ffmpeg]
    C1 -.-> |[{image, timestamp, ...}]| J1

    J1 --> J2((track<br/>job))
    J2 -.-> C2[Pose Tracker<br/>yolo]
    C2 -.-> |{tracks, frame_count}| J2

    J2 --> Output((Output<br/>report))
```

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| `video` | video (file) | 是 | - | 输入视频文件 |
| `frame_interval` | number | 否 | 5 | 提取时每 N 帧采样一次 |
| `sampled_frame_rate` | number | 否 | 6.0 | *采样* 序列的每秒帧数，用于推导逐帧时间戳；应设为 `source_fps / frame_interval` |
| `tracker` | string | 否 | `bytetrack` | 底层 ultralytics 跟踪器：`bytetrack`（默认，快）或 `botsort`（在遮挡下略好，算力消耗更多） |
| `min_confidence` | number | 否 | 0.4 | YOLO 最低检测置信度（0.0 – 1.0）。低于该分数的检测不会进入跟踪器 |
| `min_frame_count` | number | 否 | 3 | 出现于少于该数量采样帧的轨迹会被丢弃 |
| `merge_gap` | number | 否 | 1.0 | 相邻分段间隔小于该秒数时合并 |
| `return_keypoints` | boolean | 否 | true | 每个分段返回代表帧的关键点（布局由 `skeleton_format` 决定） |
| `return_skeleton_image` | boolean | 否 | false | 为每个分段的代表帧在黑色画布上渲染一张骨架图 |
| `skeleton_format` | string | 否 | `natural` | 关键点与骨架图共享的骨架拓扑：`natural`（COCO 17-point）或 `openpose`（BODY_18，ControlNet-ready） |

注意：跟踪器以*采样*的 fps（而非源 fps）供给。若在 30 fps 源上设置 `frame_interval=5`，请使用 `sampled_frame_rate=6.0`。错误值不会破坏跟踪本身，但会按比例移动所有报告的时间戳。

#### 输出格式

`report` 是一个 JSON 对象，包含：

| 字段 | 类型 | 描述 |
|------|------|------|
| `tracks` | array | 跟踪器分配的每个身份一个条目。见下文。 |
| `frame_count` | integer | 分析的采样帧总数 |

每个 `tracks[i]` 条目：

| 字段 | 类型 | 描述 |
|------|------|------|
| `track_id` | integer | 跟踪器为该人员分配的 id。在单次跟踪运行内稳定，不可跨运行移植。 |
| `segments` | array | `{start_time, end_time, duration, score, bounding_box, ...}` 列表。见下文。 |
| `frame_count` | integer | 该轨迹出现的采样帧数 |
| `score` | number | 该轨迹所有帧中的最高检测置信度 |

每个 `segments[j]` 条目：

| 字段 | 类型 | 描述 |
|------|------|------|
| `start_time` | string | `H:MM:SS.mmm` 时间码形式的分段起点 |
| `end_time` | string | `H:MM:SS.mmm` 时间码形式的分段终点 |
| `duration` | string | `H:MM:SS.mmm` 时间码形式的 `end_time - start_time` |
| `score` | number | 该分段代表帧（分段内得分最高帧）的检测置信度 |
| `bounding_box` | object | 代表帧中的 `{x, y, width, height}`（像素坐标） |
| `keypoints` | array | 代表帧的关键点 `{x, y, visibility}`（`skeleton_format=natural` 时为 17 个 COCO 点，`skeleton_format=openpose` 时为 18 个 OpenPose BODY 点）。仅在 `return_keypoints` 启用时存在 |
| `skeleton_image` | image | 黑色画布上的 PNG 编码骨架（布局由 `skeleton_format` 决定）。仅在 `return_skeleton_image` 启用时存在 |

示例（`return_keypoints: false`、`return_skeleton_image: false`）：

```json
{
  "report": {
    "tracks": [
      {
        "track_id": 1,
        "segments": [
          { "start_time": "0:00:02.000", "end_time": "0:00:08.500", "duration": "0:00:06.500", "score": 0.92, "bounding_box": { "x": 240, "y": 90, "width": 180, "height": 460 } },
          { "start_time": "0:00:14.000", "end_time": "0:00:17.000", "duration": "0:00:03.000", "score": 0.87, "bounding_box": { "x": 210, "y": 80, "width": 200, "height": 470 } }
        ],
        "frame_count": 21,
        "score": 0.92
      }
    ],
    "frame_count": 40
  }
}
```

### 渲染 ControlNet-Ready 骨架图

设置 `return_skeleton_image: true` 和 `skeleton_format: openpose`，可获得每个分段按标准 OpenPose 调色板绘制的 BODY_18 骨架图。将扁平化的 `skeleton_images` 列表送入下游图像处理器 / ControlNet 组件，即可无需重做检测地获得每个分段的姿态参考。

```bash
model-compose run --input '{
  "video": "/path/to/clip.mp4",
  "return_skeleton_image": true,
  "skeleton_format": "openpose"
}'
```

## 系统要求

### 最低要求
- **内存**：4GB（建议 8GB+）
- **磁盘空间**：`yolov8n-pose.pt` 检查点约 10 MB（`s / m / l / x` 变体更大）
- **CPU**：现代 x86_64 或 ARM64 处理器
- **互联网**：首次模型下载时需要

### 性能说明
- 检测成本随采样帧数线性增长——选择 `frame_interval`，使采样 fps 覆盖希望捕获的最短分段（例如以 6 fps 采样可干净捕获 ≥ 0.5 s 的分段）
- 跟踪器需要足够的时间密度才能关联检测；若 `sampled_frame_rate` 过低（例如 < 2 fps），同一个人可能反复被分配新的 `track_id`
- GPU（CUDA / MPS）显著提升吞吐
- 首次运行需下载检查点并初始化跟踪器，之后的运行更快

## 自定义

### 更密集的采样

降低 `frame_interval` 并相应提高 `sampled_frame_rate`。对于 30 fps 源，每 2 帧采样一次得到 15 fps：

```bash
model-compose run --input '{"video": "clip.mp4", "frame_interval": 2, "sampled_frame_rate": 15.0}'
```

更密集的采样以运行时间换来更稳定的轨迹（id 切换更少）。

### 切换跟踪器

BoT-SORT 相较于 ByteTrack 应用了类似再识别的特征和卡尔曼滤波改进。稍重一些，但在短暂遮挡中通常能更稳定地保持 id：

```bash
model-compose run --input '{"video": "clip.mp4", "tracker": "botsort"}'
```

两种跟踪器均使用 ultralytics 默认的 `bytetrack.yaml` / `botsort.yaml` 配置。若要调整跟踪器参数（关联阈值、缓冲区大小等），在工作目录下放一个同名的自定义 YAML——ultralytics 会自动拾取。

### 使用更高精度的变体

将 `model.url`（或本地已下载文件的 `model.path`）指向更重的 YOLOv8-pose 检查点：

```yaml
components:
  - id: pose-tracker
    model:
      provider: local
      url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8m-pose.pt
```

可用变体（精度 ↑，速度 ↓）：`yolov8n-pose`、`yolov8s-pose`、`yolov8m-pose`、`yolov8l-pose`、`yolov8x-pose`。

### 过滤弱轨迹

提高 `min_frame_count` 以丢弃只出现在少量采样帧中的轨迹——通常是噪声或短暂走过帧边缘的人：

```bash
model-compose run --input '{"video": "clip.mp4", "min_frame_count": 10}'
```

### 物化帧列表（非流式）

本示例以流模式运行提取器。若希望先物化完整帧列表（例如在 `for-each` 任务中检视或持久化到磁盘），移除 `streaming` 并把投影改成 `[*]`：

```yaml
- id: frame-extractor
  type: video-frame-extractor
  driver: ffmpeg
  action:
    video: ${input.video}
    frame_interval: ${input.frame_interval}
    streaming: false
    output: ${result[*].image}
```

`pose-tracking` 对物化列表和 async iterator 均透明处理。

## 故障排查

### 常见问题

1. **`frame_rate` 不匹配**：若时间码看起来不对，确认 `sampled_frame_rate` 等于 `source_fps / frame_interval`。错误值不会破坏跟踪本身，但会按比例移动所有报告的时间戳。
2. **未返回轨迹**：提高采样率（降低 `frame_interval`）、降低 `min_frame_count`，或降低 `min_confidence`——该人员可能只出现在单一采样帧中或低于阈值被检测到。
3. **同一个人被拆成多条轨迹**：提高 `sampled_frame_rate`（更密集的采样），或尝试 `tracker: botsort`。长时间遮挡仍会触发新的 id——内置跟踪器不会在大间隔中进行基于外观的再识别。
4. **两个人被并入一条轨迹**：ByteTrack / BoT-SORT 下很少见，但在两人紧密交错时可能出现。更密集的采样与 BoT-SORT 会有帮助。
5. **`lap` 安装失败**：`lap` 是跟踪器使用的 C 扩展。macOS 上可能需要 Xcode 命令行工具（`xcode-select --install`）；Linux 上需要 `gcc` 工具链。

### 性能优化

- **GPU**：安装与硬件匹配的 CUDA / MPS 版 PyTorch——ultralytics 会使用 `torch` 找到的那一个
- **模型大小**：`yolov8n-pose` 最快；只有在小变体漏检目标（例如背景中的小人物）时才升级
- **采样率**：最大的调节杠杆——采样 fps 减半，运行时间大致减半；但过于稀疏的采样会削弱 id 稳定性

## 相关示例

- `pose-detection`：使用同一 BlazePose / YOLO 系列的单图像姿态估计（无跟踪、无视频）
- `face-tracking`：面向人脸的基于身份嵌入的对应版本
