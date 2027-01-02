# 人体网格恢复示例 — GEM-X

此示例演示如何通过 model-compose 的 `human-mesh-recovery` 任务，使用 **NVIDIA GEM-X** 从单张图像恢复 SOMA 人体参数和带姿态的 3D 网格。

## 概述

GEM-X 使用 DINOv3 ViT-H/16+ 主干和基于 Transformer 的姿态头，对裁剪后的人物补丁回归 SOMA 参数化人体模型。驱动程序打包了 YOLOX-X 人物检测器，因此您只需提供未裁剪的 RGB 图像；检测器定位人物并生成每人的正方形裁剪，姿态头在 max-side focal 针孔相机下对每个裁剪运行。

与基于 SMPL/SMPL-X 的管道不同，**SOMA 没有访问限制** — NVIDIA 公开分发模型权重和几何资源包，因此基础运行不需要许可协议同意或手动下载。

该工作流返回一个同时携带恢复的姿态数据和 3D 网格的结构化字典：

1. **SOMA 参数** — 姿态头回归的 76 个局部关节旋转 + 身份/形状系数。
2. **3D 关节** — 相机坐标系下的关节位置（米）。
3. **2D 关节** — 投影到输入图像上的关节位置（可选）。
4. **网格** — 带姿态的 GLB，包含 SOMA 人体顶点和三角面拓扑，已旋转到 glTF 的 +Y-up 坐标系以便查看器正立渲染主体。
5. **相机** — GEM-X 使用的每个裁剪的 translation、主点和正方形裁剪尺寸（可选）。
6. **边界框** 和 **检测分数** — 姿态头运行的 YOLOX 裁剪区域及其置信度。

## 准备工作

### 前置条件

- 已安装 model-compose 并在您的 PATH 中可用。
- 支持 CUDA 的 GPU（推荐 Ampere 或更新架构）。不支持 CPU 和 MPS — ViT-H 主干和 ONNX 人物检测器在此驱动中都是 CUDA 专用路径。
- 可安装 GEM-X、`py-soma-x` 和较新版本 torch 的 Python 环境 — 首次运行时会自动安装到隔离的 `.venv/gem-x` 中。

### 许可协议

- **GEM-X 代码**: Apache-2.0。适配的手部处理和源相机恢复部分按文件应用 `LicenseRef-OpenMDW-1.1` 例外。
- **GEM-X 模型权重**: [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/)。许可条款下允许商业使用。
- **SOMA-X 资源**: 同样在 NVIDIA Open Model License 下公开可再分发，固定在 `v0.3.3` 资源修订版。
- **YOLOX-X HumanArt 检测器**: Apache-2.0。来自 OpenMMLab `mmpose` 发布存档。

### 环境配置

进入示例目录：
```bash
cd examples/model-tasks/human-mesh-recovery/gem-x
```

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动会创建 `.venv/gem-x`，安装 torch + transformers + `py-soma-x` 以及从 GitHub 获取的上游 `gem` 包，并下载三个打包资源：来自 `nvidia/GEM-X` 的 GEM-X 人体检查点（约 2 GB）、来自 `nvidia/SOMA-X @ v0.3.3` 的 SOMA 几何资源（约 200 MB）、以及来自 OpenMMLab 的 YOLOX HumanArt ONNX 存档（约 370 MB）。产物缓存位置为 `~/.cache/mindor/models/`。控制器准备就绪前预计需 10-20 分钟。

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 最小调用 — 恢复 SOMA 参数、3D 关节和 GLB 网格
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img"}'

   # 群体场景 — 最多恢复 5 人（输出仍按 person[0] 呈现）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/group.jpg" \
     -F 'input={"image": "@img", "max_person_count": 5}'

   # 加入 2D 关节投影和每个裁剪的相机
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "return_joints_2d": true, "return_camera": true}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `image`
   - 可选设置 `max_person_count`、切换 `return_joints_2d` / `return_camera`，或在低光场景下降低 `min_confidence`
   - 点击 "Run Workflow" → 3D 查看器中显示带姿态的 GLB，并与恢复的 SOMA 元数据 / 关节一起呈现

## 配置参考

### 组件字段

| 字段              | 说明                                                                                                                      | 默认值  |
|-------------------|---------------------------------------------------------------------------------------------------------------------------|---------|
| `task`            | 必须为 `human-mesh-recovery`。                                                                                            | —       |
| `driver`          | 必须为 `custom`。                                                                                                         | —       |
| `family`          | 必须为 `gem-x`。                                                                                                          | —       |
| `model`           | GEM-X 人体检查点来源。默认过滤 `nvidia/GEM-X` 中的 `body_s240000.ckpt` + `body_config.json`，可覆盖指向镜像或预先下载的目录。 | auto    |
| `soma`            | SOMA 0.3.3 几何资源包。默认使用 HuggingFace 上的 `nvidia/SOMA-X @ v0.3.3`，在离线部署时可用本地路径覆盖。                  | auto    |
| `person_detector` | YOLOX-X HumanArt ONNX。默认使用 OpenMMLab 发布存档（自动解压），可用本地 `.onnx` 文件或其他检测器存档覆盖。                | auto    |
| `device`          | 计算设备。必须解析为 `cuda` — GEM-X 不支持 CPU 或 MPS。                                                                   | `auto`  |

### 动作字段

| 字段                    | 说明                                                                                     | 默认值  |
|-------------------------|------------------------------------------------------------------------------------------|---------|
| `image`                 | 输入图像（单张、列表或流）。                                                             | —       |
| `max_person_count`      | 每张图像恢复的最大人数，按检测器置信度排序。                                             | `1`     |
| `return_joints_3d`      | 是否在每个人上包含 3D 关节位置（米、相机坐标系）。                                       | `true`  |
| `return_joints_2d`      | 是否在每个人上包含 2D 投影关节位置。                                                     | `false` |
| `return_vertices`       | 是否在每个人上包含原始 SOMA 顶点。                                                       | `false` |
| `return_mesh`           | 是否在每个人上包含带姿态的 GLB 网格文件。                                                | `true`  |
| `return_camera`         | 是否在每个人上包含每个裁剪的相机参数（translation、主点、裁剪尺寸）。                    | `false` |
| `return_metadata`       | 是否在每个人上包含姿态头回归的 SOMA 参数。                                               | `true`  |
| `params.min_confidence` | 调用姿态头之前应用的检测器置信度阈值。                                                   | `0.5`   |
| `params.rescale_factor` | 输入姿态头之前，围绕每个检测到的人物应用的正方形裁剪放大因子。                           | `1.2`   |

## 备注

- **单张图像的输出结构**：任务返回 `{"people": [...], "width": W, "height": H}`；示例的工作流随后将 `people[0]` 展平为 `mesh`、`metadata`、`joints_3d`、`joints_2d`、`camera`、`bounding_box` 和 `score`。当检测器未能找到置信度高于 `min_confidence` 的人时，`people` 为空，展平后的字段为 null。
- **SOMA vs SMPL**: GEM-X 回归 SOMA 参数，而非 SMPL。拓扑、关节数（76 个局部旋转）和网格顶点布局与 SMPL/SMPL-X 不同，因此 SOMA 输出不能不经重绑定就直接对接 SMPL 重定向管道。
- **GLB 方向**：导出的网格绕 X 轴旋转了 180°，以便使用 +Y-up 的 glTF 查看器正立渲染主体；GEM-X 内部相机坐标系为 +Y down / +Z forward。
- **相机模型**：在未提供显式 intrinsics 时，GEM-X 使用带 max-side focal 估计（`focal = max(width, height)`）的透视针孔相机。返回的 translation 位于相机坐标系中，而非世界坐标系。
- **手部与动作支持**：本示例仅涵盖单张图像的人体姿态恢复。GEM-X 上游还提供手部（受限 `nvidia/EgoHand-v1`）和视频动作模型，但尚未接入此驱动。
- **隔离的运行时**：模型工作进程在 `.venv/gem-x` 中运行，这样 GEM-X 的 torch>=2.10 和 `transformers==5.3.0` 版本锁定不会与控制器的 site-packages 冲突。驱动程序拒绝在控制器的原生环境中运行。
- **必须使用 CUDA**：在非 CUDA 主机上，驱动程序拒绝加载，而不是回退到有缺陷的路径。
- **VRAM**：单人图像峰值约 6-8 GB；1080p 下 5 人群体场景约 10-12 GB。16 GB 消费级显卡可轻松处理典型的多人合影；NVIDIA 模型卡中提到的 A100 80GB 为训练配置，并非推理所需。
- **首次运行较慢**：首次启动时 venv 配置和权重/资源下载预计需 10-20 分钟。后续运行复用已缓存的 venv 和产物。
