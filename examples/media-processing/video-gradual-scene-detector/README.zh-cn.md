# Video Gradual Scene Detector 示例

此示例演示如何使用 model-compose 的 `video-gradual-scene-detector` 组件捕获硬切检测器漏掉的场景边界——淡入淡出、溶解、擦除、滑动。

## 概述

硬切检测器（如 PySceneDetect）将边界视为"一帧已经是下一个镜头"——帧间差异大。渐变过渡在多帧中缓慢改变画面，每一步变化很小，硬切检测器不会触发。此示例提供 2 个工作流：

1. **仅渐变**：仅扫描视频中的渐变过渡并返回
2. **硬切 + 渐变**：将 PySceneDetect（硬切）与渐变扫描器结合，输出两种边界且无重复

## 准备

### 先决条件

- 已在 PATH 中安装 model-compose
- 已安装 FFmpeg（`video-frame-extractor` 需要）
- Python 依赖在首次运行时自动安装：
  - `numpy`、`opencv-python`（渐变扫描器用）
  - `scenedetect[opencv]`（`cut-detector` 工作流用）

### 设置

进入此示例目录：
```bash
cd examples/media-processing/video-gradual-scene-detector
```

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

   服务启动后：
   - API 端点：http://localhost:8080/api
   - Web UI：http://localhost:8081

2. **运行工作流：**

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 从下拉菜单选择工作流
   - 上传视频文件
   - 点击 "Run Workflow"

   **使用 CLI：**
   ```bash
   # 仅渐变过渡
   model-compose run detect-gradual --input '{"video": "/path/to/video.mp4"}'

   # 硬切 + 渐变过渡结合
   model-compose run detect-all-boundaries --input '{"video": "/path/to/video.mp4"}'
   ```

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "workflow=detect-gradual" \
     -F "video=@/path/to/video.mp4"
   ```

## 组件说明

### Video Gradual Scene Detector 组件

- **类型**：`video-gradual-scene-detector`
- **用途**：扫描解码后的帧序列，查找淡入淡出 / 溶解 / 擦除 / 滑动
- **驱动**：
  - `opencv` - Farneback 光流门控扫描器（目前唯一驱动）

### 与 `video-scene-detector` 配合

- `video-scene-detector` 直接从视频文件找硬切
- `video-gradual-scene-detector` 接收解码后的帧（来自 `video-frame-extractor`）和可选的 `known_boundaries` 列表——这些边界周围的窗口会被跳过，避免同一边界被重复报告

## 工作流详情

### 1. Detect Gradual Transitions

**ID**：`detect-gradual`
**说明**：仅扫描视频中的渐变过渡。

#### 输入参数

| 参数 | 类型 | 必需 | 默认 | 说明 |
|-----------|------|----------|---------|-------------|
| `video` | file | 是 | - | 要分析的视频文件 |

### 2. Detect Hard Cuts + Gradual Transitions

**ID**：`detect-all-boundaries`
**说明**：在一个视频中同时找到硬切和渐变过渡。输出同时包含两个列表。

#### 输入参数

| 参数 | 类型 | 必需 | 默认 | 说明 |
|-----------|------|----------|---------|-------------|
| `video` | file | 是 | - | 要分析的视频文件 |

### 输出格式

每条渐变过渡记录：

| 字段 | 类型 | 说明 |
|-------|------|-------------|
| `start_frame` | integer | 仍然显示旧镜头的最后一帧 |
| `end_frame` | integer | 完全显示新镜头的第一帧 |
| `boundary_frame` | integer | 新镜头接管的帧（progress 跨过 0.5） |
| `frame_rate` | number | 用于窗口长度换算的源帧率 |

#### 示例输出（`detect-gradual`）

```json
{
  "gradual": [
    {
      "start_frame":    412,
      "end_frame":      428,
      "boundary_frame": 420,
      "frame_rate":      30.0
    }
  ]
}
```

#### 示例输出（`detect-all-boundaries`）

```json
{
  "hard_cuts": [
    { "index": 0, "start_frame": 0,   "end_frame": 370, ... },
    { "index": 1, "start_frame": 370, "end_frame": 860, ... }
  ],
  "gradual": [
    { "start_frame": 412, "end_frame": 428, "boundary_frame": 420, "frame_rate": 30.0 }
  ]
}
```

## 自定义

### 调整扫描器

打开 `model-compose.yml`，在 gradual detector 动作下添加任意 `opencv` 驱动字段：

```yaml
- id: gradual-detector
  type: video-gradual-scene-detector
  driver: opencv
  action:
    frames: ${input.frames}
    frame_rate: 30
    window_lengths: ["200ms", "350ms", "600ms", "1s", "1.5s"]
    plateau_share: 0.3
    motion_warp_threshold: 0.45
    endpoint_min_std: 12.0
```

| 字段 | 默认 | 作用 |
|-------|---------|-------------|
| `window_lengths` | `["200ms", "350ms", "600ms", "1s", "1.5s"]` | 扫描器在每个位置尝试的过渡长度候选 |
| `plateau_share` | `0.3` | "之前"和"之后"相对于窗口整体变化需要多稳定 |
| `motion_warp_threshold` | `0.45` | 越小对平移/推拉拒绝越严格（可能连带剔除真实过渡） |
| `endpoint_min_std` | `12.0` | 拒绝平坦背景上的淡入淡出（黑底字幕卡）。要检测它们才降低此值 |

### 帧率很重要

将提取器的 `frame_rate` 设置为源的原生帧率。降采样（如 30 fps 源使用 `frame_rate: 10`）会把短过渡（快速擦除、闪光）压缩为几帧，plateau/ramp/plateau 结构就读不出来。

### 此检测器不做分类

它找到边界但不标记为 fade / dissolve / wipe / slide。要为每个边界分配类型，请在后面链接 `video-scene-transition-classifier`。
