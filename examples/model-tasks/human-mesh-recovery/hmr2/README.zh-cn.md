# 人体网格恢复示例 — HMR2

此示例演示如何通过 model-compose 的 `human-mesh-recovery` 任务，使用 **HMR2.0 (4D-Humans)** 从单张图像恢复 SMPL 人体参数和带姿态的 3D 网格。

## 概述

HMR2 回归输入图像中每个可见人物的形状 (β)、姿态 (θ) 和相机参数，产生一个 SMPL 兼容的参数化人体。驱动程序打包了用于人物检测的 ViTDet，因此您只需提供未裁剪的 RGB 图像；检测器定位人物，围绕每个人裁剪正方形补丁，然后 HMR2 在该补丁上运行。

该工作流返回一个同时携带恢复的姿态数据和 3D 网格的结构化字典：

1. **SMPL 参数** (`global_orient`, `body_pose`, `betas`) — 原始回归目标，可直接用于重定向、动画或物理仿真等下游任务。
2. **3D 关节** — 以米为单位、以根关节为中心的 SMPL 44 个关节位置。
3. **2D 关节** — 投影到输入图像上的关节位置（可选）。
4. **网格** — 带姿态的 GLB，包含 SMPL 6890 个顶点和三角面拓扑，已旋转到 glTF 的 +Y-up 坐标系以便查看器正立渲染主体。
5. **相机** — HMR2 的弱透视相机，以焦距 + 平移 + 主点形式提供（可选）。
6. **边界框** 和 **检测分数** — HMR2 运行时的 ViTDet 裁剪区域及其置信度。

## 准备工作

### 前置条件

- 已安装 model-compose 并在您的 PATH 中可用。
- 支持 CUDA 的 GPU。不支持 CPU 和 MPS — Detectron2 和 HMR2 的 ViT 主干仅支持 CUDA。
- 可安装 Detectron2 和上游 `hmr2` 包的 Python 环境 — 首次运行时会自动安装到隔离的 `.venv/hmr2` 中。

### SMPL 人体模型（必需）

HMR2 将参数回归到 SMPL 人体模型，该模型受 SMPL 许可协议限制。您必须手动下载 neutral 人体模型 `.pkl`：

1. 在 [smpl.is.tue.mpg.de](https://smpl.is.tue.mpg.de/) 注册并接受许可协议。
2. 从 "SMPL for Python users" 页面下载 SMPL v1.0.0 `basicmodel_neutral_lbs_10_207_0_v1.0.0.pkl`（或 v1.1.0 对应文件）。
3. 让组件的 `smpl_model` 指向该文件。示例 YAML 期望路径为 `models/smpl/basicmodel_neutral_lbs_10_207_0_v1.1.0.pkl`。

缺少 SMPL 文件时，HMR2 在模型加载阶段就会初始化失败。

### 许可协议

- **HMR2 (4D-Humans)**: MIT License。
- **ViTDet / Detectron2**: Apache 2.0。
- **SMPL 人体模型**: 除非向 Max Planck Institute 购买商业许可，否则仅限研究用途。在任何嵌入模型参数的产品发布前，请仔细阅读 [SMPL 许可协议](https://smpl.is.tue.mpg.de/bodylicense.html)。

### 环境配置

进入示例目录：
```bash
cd examples/model-tasks/human-mesh-recovery/hmr2
```

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动会创建 `.venv/hmr2`，安装 torch + Detectron2 + `hmr2`，并从上游 4D-Humans 项目页面下载 HMR2 打包资源（ViT 主干 + ViTDet 检测器 + 模型配置，约 2 GB）。缓存位置为 `~/.cache/mindor/models/hmr2`。控制器准备就绪前预计需 5-15 分钟。

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 最小调用 — 恢复 SMPL 参数、3D 关节和 GLB 网格
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img"}'

   # 群体场景 — 最多恢复 5 人（输出仍按 person[0] 呈现）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/group.jpg" \
     -F 'input={"image": "@img", "max_person_count": 5}'

   # 加入 2D 关节投影和弱透视相机
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "return_joints_2d": true, "return_camera": true}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `image`
   - 可选设置 `max_person_count`、切换 `return_joints_2d` / `return_camera`，或在低光场景下降低 `min_confidence`
   - 点击 "Run Workflow" → 3D 查看器中显示带姿态的 GLB，并与恢复的 SMPL 元数据 / 关节一起呈现

## 配置参考

### 组件字段

| 字段         | 说明                                                                                     | 默认值   |
|--------------|------------------------------------------------------------------------------------------|----------|
| `task`       | 必须为 `human-mesh-recovery`。                                                           | —        |
| `driver`     | 必须为 `custom`。                                                                        | —        |
| `family`     | 必须为 `hmr2`。                                                                          | —        |
| `model`      | HMR2 打包资源来源。默认使用上游 4D-Humans 压缩包并缓存到 `~/.cache/mindor/models/hmr2`，可覆盖指向镜像或预先下载的目录。 | auto     |
| `smpl_model` | 受许可限制的 SMPL neutral `.pkl` 文件路径。                                              | —        |
| `device`     | 计算设备。必须解析为 `cuda` — HMR2 不支持 CPU 或 MPS。                                   | `auto`   |

### 动作字段

| 字段                    | 说明                                                                                     | 默认值  |
|-------------------------|------------------------------------------------------------------------------------------|---------|
| `image`                 | 输入图像（单张、列表或流）。                                                             | —       |
| `max_person_count`      | 每张图像恢复的最大人数，按检测器置信度排序。                                             | `1`     |
| `return_joints_3d`      | 是否在每个人上包含 3D 关节位置（米、以根关节为中心）。                                   | `true`  |
| `return_joints_2d`      | 是否在每个人上包含 2D 投影关节位置。                                                     | `false` |
| `return_vertices`       | 是否在每个人上包含原始 SMPL 顶点（6890×3）。                                             | `false` |
| `return_mesh`           | 是否在每个人上包含带姿态的 GLB 网格文件。                                                | `true`  |
| `return_camera`         | 是否在每个人上包含弱透视相机参数。                                                       | `false` |
| `return_metadata`       | 是否在每个人上包含 SMPL 参数 (`global_orient`, `body_pose`, `betas`)。                   | `true`  |
| `params.min_confidence` | 调用 HMR2 之前应用的检测器置信度阈值。                                                   | `0.5`   |
| `params.rescale_factor` | 裁剪到模型输入前，围绕每个检测到的人物边界框应用的缩放因子。                             | `2.0`   |

## 备注

- **单张图像的输出结构**：任务返回 `{"people": [...], "width": W, "height": H}`；示例的工作流随后将 `people[0]` 展平为 `mesh`、`metadata`、`joints_3d`、`joints_2d`、`camera`、`bounding_box` 和 `score`。当检测器未能找到置信度高于 `min_confidence` 的人时，`people` 为空，展平后的字段为 null。
- **GLB 方向**：导出的网格绕 X 轴旋转了 180°，以便使用 +Y-up 的 glTF 查看器正立渲染主体；HMR2 内部坐标系与图像对齐（+Y down）。
- **仅 SMPL**：HMR2 不回归手部关节（MANO）或面部表情（FLAME）。如需更具表现力的全身（SMPL-X），可接入其他驱动 family，本示例不包含该路径。
- **弱透视相机**：HMR2 的相机是裁剪补丁坐标系下的 (scale, tx, ty) 弱透视估计，而非世界坐标系中的完整透视相机。报告的 `focal_length` 是训练时使用的常量，用于将关节放缩到米制。
- **隔离的运行时**：模型工作进程在 `.venv/hmr2` 中运行，这样 Detectron2 对 torch 的版本锁定不会与控制器的 site-packages 冲突。驱动程序拒绝在控制器的原生环境中运行。
- **必须使用 CUDA**：在非 CUDA 主机上，驱动程序拒绝加载，而不是回退到有缺陷的路径。
- **VRAM**：单人图像峰值约 4 GB；1080p 下 5 人群体场景约 6 GB。12 GB 消费级显卡可轻松处理典型的多人合影。
- **首次运行较慢**：首次启动时 venv 配置和权重下载预计需 5-15 分钟。后续运行复用已缓存的 venv 和产物。
