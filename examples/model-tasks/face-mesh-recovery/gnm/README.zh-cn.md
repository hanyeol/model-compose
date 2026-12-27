# 面部网格恢复模型任务示例 (GNM)

此示例演示如何使用 model-compose 内置的 `face-mesh-recovery` task 和 Google 的 **GNM Head Prediction** 模型，从单张图像中恢复密集面部关键点和头部网格参数。首次模型下载之后完全离线运行。

## 概述

工作流在每张输入图像上执行 GNM 的两阶段流水线：

1. **关键点回归 (GLR)** — 在图像平面上预测 729 个密集面部关键点，并可选预测每个关键点的不确定度 (`sigmas`)。
2. **网格回归 (GMR)** — 以关键点驱动的人脸裁剪为输入，在单次前馈中回归 GNM identity、expression、head rotation 和相机坐标系下的 translation。
3. **迭代检测** — 由关键点模型派生的 iterative detector 在裁剪前定位并收紧人脸边界框；低置信度检测将被丢弃。
4. **无外部 API** — 首次模型拉取后完全离线，检查点缓存到 model-compose 共享缓存根目录。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 主机上安装了 **Python ≥ 3.12**（GNM pin 了 `python_requires>=3.12`）；通过组件的 `virtualenv` 运行时将 GNM 安装与主机解释器隔离。
- 首次运行需要互联网访问（拉取 git repository 和 GNM 检查点）
- 可选：支持 CUDA 的 GPU — GNM 使用的 JAX 栈默认在 CPU 上运行，当存在 CUDA 时会透明地利用它。

### 模型信息

GNM（Google 的头部几何模型）提供本示例调用的两个公开 prediction 栈：

| 模型  | Preset           | 角色                                                    | 备注                                     |
|-------|------------------|---------------------------------------------------------|------------------------------------------|
| GLR   | `vit-large`      | 729 关键点密集回归（默认）                              | 精度更高，速度更慢                       |
| GLR   | `edge-xxs`       | 轻量级关键点回归                                        | 更快，适合边缘部署                       |
| GMR   | `vit-large`      | 网格参数回归（identity / expression / pose）            | 当前唯一公开的变体                       |

所有检查点由 `gnm.prediction` 在首次使用时下载，并缓存在 `<model-compose cache root>/gnm/prediction/` 下。可通过组件的 `model.path:` 覆盖缓存位置。

Upstream repo: https://github.com/google/GNM

## 如何运行

1. **启动服务：**
   ```bash
   model-compose up
   ```

   首次启动会配置 virtualenv 并安装 `google-gnm[predict]`（JAX、optax、ai-edge-litert、Pillow、numpy）。后续启动将重用该环境。

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/face.jpg" \
     -F 'input={"image": "@image"}'
   ```

   **使用 Web UI：**
   - 打开 http://localhost:8081
   - 上传一张人脸图像
   - 点击 "Run Workflow"

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/face.jpg"}'
   ```

## 组件详情

### GNM Face Mesh Recovery 组件

- **Type**：带有 `face-mesh-recovery` task 的 Model 组件
- **Driver**：`custom`
- **Family**：`gnm`
- **Runtime**：`virtualenv`（必需：GNM 仅支持 git 安装且 pin 了 Python ≥ 3.12）
- **Backend**：JAX（默认 CPU，存在 CUDA 时使用）
- **并发**：`max_concurrent_count: 1` — 加载的 JAX 图对于并发 `predict_from_*` 调用不是线程安全的

### 为什么使用 virtualenv 运行时？

GNM 没有 PyPI 发布，只能从 git 安装。它也 pin 了许多主机解释器未提供的更新 Python 版本，并且其 `predict` extra 拉取了大型 JAX/optax 栈，最好与无关组件隔离。`model-compose.yml` 中的 `runtime: virtualenv` 设置让 model-compose 为此组件专门创建并重用一个 venv。

## 工作流详情

### "GNM Single-Image Head Mesh Recovery" 工作流（默认）

**描述**：从单张图像恢复密集面部关键点和 GNM Head 网格参数。

#### Job Flow

```mermaid
graph TD
    J1((Default<br/>job))
    C1[GNM Face Mesh Recovery<br/>component]

    J1 -.-> C1
    C1 -.-> |landmarks + mesh params| J1

    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### 输入参数

| 参数                      | 类型    | 必需 | 默认值  | 描述                                                                     |
|---------------------------|---------|------|---------|--------------------------------------------------------------------------|
| `image`                   | image   | 是   | -       | 单张输入人脸图像（文件路径、URL 或 multipart 上传）。                   |
| `return_landmarks`        | boolean | 否   | `true`  | 是否在输出中包含 729 个密集关键点图像坐标。                             |
| `return_landmark_sigmas`  | boolean | 否   | `false` | 是否包含每个关键点的预测不确定度。                                      |
| `return_mesh_params`      | boolean | 否   | `true`  | 是否包含 GNM identity / expression / rotations / translation。          |
| `return_bounding_box`     | boolean | 否   | `true`  | 是否包含用于裁剪的检测人脸区域。                                        |
| `min_confidence`          | number  | 否   | `0.5`   | 返回人脸所需的最小 detector 置信度（0.0–1.0）。                         |

#### 输出格式

| 字段              | 类型   | 描述                                                                        |
|-------------------|--------|-----------------------------------------------------------------------------|
| `landmarks`       | json   | 729 个 `[x, y]` 图像平面关键点坐标数组。                                    |
| `landmark_sigmas` | json   | 每个关键点的预测不确定度值（不可用时为 `null`）。                           |
| `mesh_params`     | json   | 包含 `identity`、`expression`、`rotations`、`translation` 向量的对象。      |
| `bounding_box`    | json   | 检测到的人脸区域 `{ "x", "y", "width", "height" }`。                        |
| `confidence`      | number | Detector 置信度分数。                                                       |
| `width`           | number | 原始图像宽度（像素）。                                                      |
| `height`          | number | 原始图像高度（像素）。                                                      |

当未检测到人脸（或所有检测都低于 `min_confidence`）时，所有人脸字段都会被省略，内部返回 `faces: []`；工作流顶层的 `landmarks` / `mesh_params` / `bounding_box` / `confidence` 将为空。

#### 示例输出

```json
{
  "landmarks": [[312.4, 198.1], [315.2, 201.8], "..."],
  "landmark_sigmas": null,
  "mesh_params": {
    "identity":    [0.0421, -0.0173, "..."],
    "expression":  [0.0023,  0.0412, "..."],
    "rotations":   [[0.998, -0.012, 0.062], "..."],
    "translation": [0.0025, -0.0071, 0.4812]
  },
  "bounding_box": { "x": 182, "y": 96, "width": 268, "height": 304 },
  "confidence": 0.973,
  "width": 1024,
  "height": 1024
}
```

## 自定义

### 切换到轻量级 landmark preset

在低端硬件上以精度换取吞吐量：

```yaml
component:
  landmark_preset: edge-xxs
  mesh_preset: vit-large
```

### 覆盖缓存目录

GNM 默认将检查点写入 `<model-compose cache root>/gnm/prediction/`。将其指向共享磁盘或预填充缓存：

```yaml
component:
  model:
    path: /mnt/models/gnm
```

### 提高置信度阈值

拒绝边缘检测（当向期望可靠 mesh 参数的下游 renderer 提供数据时很有用）：

```yaml
action:
  min_confidence: 0.8
```

### 精简响应

丢弃不使用的字段以减小 payload：

```yaml
action:
  return_landmarks: false
  return_landmark_sigmas: false
  return_mesh_params: true
  return_bounding_box: true
```

## 故障排除

### 常见问题

1. **"Could not find a version that satisfies the requirement python>=3.12"** — 主机 Python 对 virtualenv 运行时来说版本过旧。在运行 `model-compose up` 之前，系统级安装 Python 3.12+（例如通过 `pyenv`）。
2. **首次运行卡在 JAX / ai-edge-litert 安装** — predict extra 下载大型 wheel；首次启动允许几分钟，并验证网络出口。
3. **无错误但结果为空** — detector 未找到置信度高于 `min_confidence` 的人脸。降低阈值或确认图像中包含朝向正面、取景合理的人脸。
4. **存在 CUDA 但 GPU 未使用** — JAX 需要匹配的 `jaxlib` 构建；查看 JAX 的安装矩阵，确保组件 virtualenv 中存在 GPU 版 wheel。
5. **使用 `vit-large` 内存不足** — 将 `landmark_preset` 切换为 `edge-xxs`；当前 mesh 回归变体没有更轻量的选项。

## 关于输出

- **关键点**以图像像素坐标返回（原点位于左上角的 `(x, y)`）。
- **Mesh 参数**是 GNM 的紧凑头部表示。它们是 GNM shape/expression basis 的*系数*，而不是三角形网格 — 如果需要顶点，请使用 GNM 自带的 evaluator 和这些系数重建网格。
- **Bounding box**描述 detector 经 iterative refinement 后收紧的人脸区域，而不是 GMR 裁剪；GMR 裁剪由该 box 使用 GMR 自身的 expansion factor 在内部派生。
