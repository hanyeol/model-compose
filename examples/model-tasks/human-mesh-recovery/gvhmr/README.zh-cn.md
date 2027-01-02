# 人体网格恢复示例 — GVHMR

此示例演示如何通过 model-compose 的 `human-mesh-recovery` 任务，使用 **GVHMR** (ZJU3DV, SIGGRAPH Asia 2024) 从单目视频恢复逐帧 SMPL-X 参数和重力对齐的世界相机轨迹。

## 概述

GVHMR 在 Gravity-View 坐标系中回归单目视频的世界对齐 4D 人体运动 — 输出逐帧 SMPL-X 参数，同时产生一条与真实世界重力方向（而非仅与相机轴）一致的相机路径。驱动程序不运行自己的人物检测器或 2D 关键点网络；它消费上游 `pose-tracking` 组件的输出，在调用 SMPL-X 运动网络之前仅在内部运行 HMR2 ViT 特征提取器 + SimpleVO 两视图相机求解器。

示例提供了一个三阶段工作流：

1. **帧提取** — `ffmpeg` 以固定间隔采样视频帧。
2. **姿态跟踪** — YOLO11x-pose 为一个对象产生逐帧边界框 + COCO-17 关键点。
3. **GVHMR 恢复** — 消费帧流 + 跟踪器的检测，输出时间轴 SMPL-X 解。

工作流返回一个带有逐帧姿态数据和可选场景级相机摘要的结构化字典：

1. **`poses[]`** — 每个采样帧一个条目，每条包含：
   - 秒为单位的 `timestamp`。
   - **SMPL-X 参数** (`global_orient`, `body_pose`, `betas`, `transl`) — 可用于重定向和动画的回归目标。
   - **3D 关节** — 世界坐标系中的 SMPL-X 关节位置。
   - **2D 关键点** — 投影到输入帧中（可选）。
   - **顶点** — 原始 SMPL-X 顶点位置（可选）。
   - **网格** — 每帧一个带姿态的 GLB 文件，已旋转到 glTF 的 +Y-up 坐标系。
2. **`camera`** — 估计的全图 intrinsics 矩阵以及是否使用了 static-camera 假设（可选）。
3. **`frame_count`, `width`, `height`** — 所消费剪辑的形状元数据。

## 准备工作

### 前置条件

- 已安装 model-compose 并在您的 PATH 中可用。
- 支持 CUDA 的 GPU（示例假设 RTX 4090 级硬件）。不支持 CPU 和 MPS — GVHMR 的 HMR2 ViT 主干和 SMPL-X 前向路径仅支持 CUDA。
- 在 PATH 中安装 `ffmpeg` 供 frame-extractor 组件使用。
- 可安装上游 `gvhmr` 包（内部打包 pytorch3d + HMR2 ViT）和 `pycolmap` 的 Python 环境 — 首次运行时会自动安装到隔离的 `.venv/gvhmr` 中。

### SMPL-X 人体模型（必需）

GVHMR 将参数回归到 SMPL-X 人体模型，该模型受 SMPL-X 许可协议限制。您必须手动下载 neutral 人体模型 `.npz`：

1. 在 [smpl-x.is.tue.mpg.de](https://smpl-x.is.tue.mpg.de/) 注册并接受许可协议。
2. 下载 SMPL-X neutral 模型 (`SMPLX_NEUTRAL.npz`)。
3. 让组件的 `smplx` 指向包含该文件的目录。示例 YAML 期望路径为 `models/smplx`。

缺少 SMPL-X 文件时，GVHMR 在模型加载阶段就会初始化失败。

### 姿态跟踪工作进程

示例 YAML 中的 `pose-tracker` 组件配置了一个指向远程 `brain-wave` 主机的 `runtime.remote` 块。该主机是本仓库开发环境特有的 — 对于您自己的运行，请 **删除 `remote:` 块**（或替换为本地路径），让跟踪器与工作流其他部分一起在您机器上的 `.venv/yolo` 中运行。

### 许可协议

- **GVHMR 代码**: MIT License（参见上游 `zju3dv/GVHMR`）。
- **SMPL-X 人体模型**: 除非向 Max Planck Institute 购买商业许可，否则仅限研究用途。在任何嵌入模型参数的产品发布前，请仔细阅读 [SMPL-X 许可协议](https://smpl-x.is.tue.mpg.de/modellicense.html)。
- **Ultralytics YOLO11**: AGPL-3.0。发布前请仔细阅读 [Ultralytics 许可协议](https://www.ultralytics.com/license)。

### 环境配置

进入示例目录：
```bash
cd examples/model-tasks/human-mesh-recovery/gvhmr
```

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动会创建 `.venv/gvhmr` 和 `.venv/yolo`，安装 torch + 上游 `gvhmr` 包 + `pycolmap` + `yacs`，并从 `camenduru/GVHMR` HuggingFace 镜像下载 GVHMR 打包资源（约 3 GB — GVHMR 检查点 + HMR2 ViT + VitPose + YOLO + DPVO 资源）。YOLO 跟踪器单独从 Ultralytics 发布页面拉取 `yolo11x-pose.pt`（约 100 MB）。产物缓存位置为 `~/.cache/mindor/models/`。控制器准备就绪前预计需 10-20 分钟。

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 最小调用 — 恢复逐帧 SMPL-X 参数、3D 关节、GLB 序列和相机轨迹
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/clip.mp4" \
     -F 'input={"video": "@vid"}'

   # 三脚架镜头 — 禁用 SimpleVO 相机求解器（世界轨迹保持与初始姿态对齐）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/tripod.mp4" \
     -F 'input={"video": "@vid", "static_camera": true}'

   # 更高采样率 — 逐帧提取，而非每秒一帧
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/clip.mp4" \
     -F 'input={"video": "@vid", "frame_interval": 1, "sampled_frame_rate": 30.0}'

   # 在多人视频中选择特定的跟踪对象（否则选择最长的轨迹）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/crowd.mp4" \
     -F 'input={"video": "@vid", "track_id": 3}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `video`
   - 可选设置 `frame_interval`、`sampled_frame_rate`，切换 `static_camera`，或在拥挤场景中选择 `track_id`
   - 点击 "Run Workflow" → 下载包含逐帧网格 + 轨迹的 JSON 负载

## 配置参考

### 组件字段 (`gvhmr`)

| 字段      | 说明                                                                                                                      | 默认值  |
|-----------|---------------------------------------------------------------------------------------------------------------------------|---------|
| `task`    | 必须为 `human-mesh-recovery`。                                                                                            | —       |
| `driver`  | 必须为 `custom`。                                                                                                         | —       |
| `family`  | 必须为 `gvhmr`。                                                                                                          | —       |
| `model`   | GVHMR 打包资源来源。默认使用 `camenduru/GVHMR`，可覆盖指向 `ryanrudes/gvhmr`、自有镜像或预先下载的目录。                  | auto    |
| `smplx`   | 包含受许可限制的 `SMPLX_NEUTRAL.npz` 的目录。                                                                             | —       |
| `device`  | 计算设备。必须解析为 `cuda` — GVHMR 不支持 CPU 或 MPS。                                                                   | `auto`  |

### 动作字段 (`gvhmr`)

| 字段                    | 说明                                                                                                                      | 默认值  |
|-------------------------|---------------------------------------------------------------------------------------------------------------------------|---------|
| `frames`                | 一段视频的有序帧图像（通常是 `video-frame-extractor` 组件的输出）。                                                       | —       |
| `tracks`                | 逐帧姿态跟踪检测（边界框 + COCO-17 关键点）；复用已设置 `return_detections: true` 和 `return_keypoints: true` 的 `pose-tracking` 组件的输出。 | —       |
| `frame_rate`            | 采样的每秒帧数；未设置 `timestamps` 时必需。                                                                              | —       |
| `timestamps`            | 以秒为单位的显式逐帧时间戳；设置时覆盖 `frame_rate`。                                                                     | `null`  |
| `return_joints_3d`      | 是否在每帧上包含 3D 关节位置（米、世界坐标系）。                                                                          | `true`  |
| `return_vertices`       | 是否在每帧上包含原始 SMPL-X 顶点位置。                                                                                    | `false` |
| `return_mesh`           | 是否在每帧上包含带姿态的 GLB 文件。                                                                                       | `true`  |
| `return_camera`         | 是否在结果中包含剪辑级相机 intrinsics。                                                                                   | `true`  |
| `return_metadata`       | 是否在每帧上包含 SMPL-X 参数 (`global_orient`, `body_pose`, `betas`, `transl`)。                                          | `true`  |
| `params.min_confidence` | 返回检测必须达到的最小置信度（由共享基础动作模式转发）。                                                                  | `0.5`   |
| `params.static_camera`  | 将输入视为三脚架拍摄；禁用 SimpleVO 两视图相机求解器，并将世界轨迹固定到初始姿态。                                        | `false` |
| `params.focal_length`   | 全画幅等效焦距（毫米）。未设置时，管道从帧大小进行估计。                                                                  | `null`  |
| `params.track_id`       | 要恢复的姿态跟踪轨迹 ID。未设置时，选择最长的轨迹。                                                                       | `null`  |

## 备注

- **每个剪辑的输出结构**：任务返回 `{"poses": [...], "frame_count": N, "width": W, "height": H, "camera": {...}}`。每个 `poses[i]` 携带一个 `timestamp`，以及动作所请求的 `metadata`、`joints_3d`、`vertices`、`mesh` 中任意项。若跟踪器产生零检测，驱动程序会报错 — GVHMR 至少需要一个被跟踪的人物。
- **世界坐标而非相机坐标**：与 HMR2（在相机坐标系中输出姿态）不同，GVHMR 在重力对齐的世界坐标系中返回 SMPL-X 参数和关节。SimpleVO 求解器产生运动网络使用的相机到世界旋转序列。
- **网格文件名**：每个逐帧 GLB 按帧顺序命名为 `mesh_0000.glb`、`mesh_0001.glb`、…，以便下游消费者将它们拼接成动画序列。
- **Static-camera 快速路径**：设置 `static_camera: true` 会跳过 SimpleVO 的 SIFT + 两视图求解器（这是最慢的非学习阶段）。用于三脚架/稳定手持镜头；对象的运动仍由运动求解器处理。
- **轨迹间隙填充**：当姿态跟踪器错过某帧时，驱动程序会保留最后观察到的姿态。长时间间隙会使运动求解器产生偏差 — 请优先采用密集的跟踪器输出（低帧间隔 + 强检测置信度）。
- **GLB 方向**：导出的网格绕 X 轴旋转了 180°，以便使用 +Y-up 的 glTF 查看器正立渲染主体；GVHMR 内部世界坐标系为 +Y down。
- **隔离的运行时**：模型工作进程在 `.venv/gvhmr` 中运行，这样 `gvhmr` 内置的 pytorch3d + HMR2 ViT 版本锁定不会与控制器的 site-packages 冲突。姿态跟踪器出于同样原因使用自己的 `.venv/yolo`。
- **必须使用 CUDA**：两个 GPU 工作进程在非 CUDA 主机上都拒绝加载，而不是回退到有缺陷的路径。
- **VRAM**：GVHMR 工作进程处理 300 帧 1080p 剪辑的峰值 VRAM 约 4-6 GB；姿态跟踪器在其自身 GPU 上额外使用约 2 GB。若删除 `remote:` 块并共享设备，两个工作进程可共用一张 16 GB 显卡。
- **首次运行较慢**：首次启动时 venv 配置和权重下载预计需 10-20 分钟。后续运行复用已缓存的 venv 和产物。
