# 图像转 3D 高斯泼溅示例（Idol）

本示例展示如何通过 model-compose 内置的 `image-to-3d` 任务，使用 **Idol**（由 speridlabs 开发）将单张图像转换为 3D 高斯泼溅（Gaussian Splat）。

## 概述

Idol 从一张 2D 图像生成 3D 高斯泼溅资产（`.ply`）。与基于网格的 image-to-3D 模型不同，输出是一组有向高斯点云，在浏览器端查看器（SparkJS、SuperSplat、Three.js）中渲染干净，也便于组合进交互式场景。

该工作流提供：

1. **本地单图高斯泼溅生成**：flow-matching DiT + 八叉树解码器 + 高斯解码器端到端运行，无需外部 API。
2. **更高的高斯上限**：`num_gaussians` 可在 `[32768, 1048576]`（自动向下取整到 32 的倍数）内任选 —— 100 万上限适合浓密植物、头发与柔和轮廓。
3. **两种输入模式**：`synthetic`（渲染/生成图像，紧裁 1.2）与 `real`（真实照片，较宽裁 1.7），按被摄主体选择。
4. **内置背景移除**：BiRefNet 作为管线的一部分加载，复杂背景在 flow 模型处理之前就被自动去除。
5. **非门控编码器镜像**：Idol 上游的 DINOv3 和 FLUX.2 VAE 编码器在 Hugging Face 上均为门控仓库。下面的默认配置将其改为社区镜像，这样普通 HF 账号也能无需申请访问即可运行管线。
6. **可选的 fast CUDA 采样器**：切换 `fast: true` 可启用融合 CUDA 内核路径（`kernels==0.19.0` + Ampere+），将消费级 GPU 的端到端推理降到 2 秒以内。

## 准备

### 前置条件

- 已安装 model-compose 并可在 PATH 中调用。
- 强烈推荐支持 CUDA 的 GPU。管线以 bfloat16 运行编码器，主干栈使用 float32 / float16；CPU 和 MPS 可运行但较慢。
- 一个能安装 `torch>=2.5`、`transformers>=4.56`、`diffusers>=0.40`、`safetensors`、`tensordict`、`plyfile`、`pillow` 的 Python 环境 —— 首次运行会自动安装到隔离的 `.venv/idol`。
- 若沿用默认的镜像编码器（`bschooled/...`、`unsloth/FLUX.2-dev`），**不需要** HuggingFace 令牌。切回门控上游（`facebook/...`、`black-forest-labs/FLUX.2-dev`）则需要同时拥有两个仓库访问权限的 HF 令牌。

### 许可

Idol 代码以 **Apache 2.0 License** 发布；模型权重遵循上游 speridlabs 的研究许可。商业使用前请查阅 [upstream LICENSE](https://github.com/speridlabs/idol-sdk/blob/main/LICENSE)。

### 为什么用高斯泼溅

与基于网格的 image-to-3D 输出相比：

- **浏览器端渲染快**：纯点云栅格化 —— 无三角形装配、无 UV 烘焙、无 PBR 着色管线。
- **视觉保真度高**：能很好地捕捉网格难以表达的柔和轮廓、头发、植物、半透明表面。
- **不是网格的替代品**：游戏引擎、DCC 工具、物理管线仍需要网格。对于 web 查看器、AR/VR、可视化，使用 Idol；需要 GLB 时，使用 Pixal3D / AniGen / Hi3D。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/image-to-3d/idol
   ```

2. （可选）若你的 HuggingFace 账号受频率限制，设置 `HF_TOKEN`：
   ```bash
   export HF_TOKEN=hf_xxx
   ```

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动会创建 `.venv/idol`，安装最小依赖集，克隆 idol-sdk，并下载主模型权重约 3 GB、DINOv3 ViT-H+ 约 1.7 GB、FLUX.2 VAE 子目录约 165 MB。控制器就绪前需要数分钟。后续运行会复用缓存的 venv 和产物。

2. **执行工作流：**

   **使用 API：**
   ```bash
   # 最小调用 —— 使用默认设置生成 .ply 泼溅
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img"}' \
     -o output.ply

   # 固定种子以获得可复现采样
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img", "seed": 42}' \
     -o output.ply

   # 照片输入 —— 使用更宽的 "real" 裁剪
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "mode": "real"}' \
     -o output.ply

   # 针对头发 / 植物的密集输出
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img", "num_gaussians": 1048576}' \
     -o output.ply
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `image`（背景任意 —— BiRefNet 会自动去除）
   - 可选设置 `mode`（`synthetic` / `real`）、`seed`、`num_gaussians`
   - 点击 "Run Workflow"，即可获得泼溅文件

3. **结果可视化**：把 `.ply` 拖入 [SparkJS](https://sparkjs.dev) 或 [SuperSplat](https://superspl.at/editor)，或在 Three.js 场景中用 `@mkkellogg/gaussian-splats-3d` 加载。

## 配置参考

### 组件字段

| 字段             | 描述                                                                                                                                              | 默认值               |
|------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|----------------------|
| `task`           | 必须为 `image-to-3d`。                                                                                                                            | —                    |
| `driver`         | 必须为 `custom`。                                                                                                                                 | —                    |
| `family`         | 必须为 `idol`。                                                                                                                                   | —                    |
| `model`          | Idol 模型仓库（HuggingFace 仓库或本地路径）。                                                                                                     | `speridlabs/idol`    |
| `device`         | 计算设备。推荐 `cuda`；关闭 `fast` 时 `mps` / `cpu` 也可工作。                                                                                    | `auto`               |
| `image_encoder`  | 覆盖图像条件编码器（当前为 DINOv3 ViT-H+/16）。标准子模块配置 — 在此处用 `precision`（`bfloat16` / `float16` / `float32`）控制编码器 dtype。      | upstream（门控）     |
| `vae`            | 覆盖潜在 VAE（当前为 FLUX.2 VAE）。标准子模块配置。                                                                                               | upstream（门控）     |
| `optimize`       | 启用 CUDA 专属采样优化（torch.compile、批量 CFG、TF32、cuDNN SDPA）。                                                                             | `true`               |
| `fast`           | 使用融合 CUDA fast 采样器。需要 `kernels==0.19.0` 与 Ampere+（sm_80+）。                                                                          | `false`              |

### 动作字段

| 字段                   | 描述                                                                                     | 默认值       |
|------------------------|------------------------------------------------------------------------------------------|--------------|
| `image`                | 输入图像（单张、列表或流）。                                                             | —            |
| `seed`                 | 用于可复现采样的随机种子。                                                               | `42`         |
| `batch_size`           | 输入为列表/流时每批处理的数量。                                                          | `1`          |
| `params.mode`          | 输入种类：`synthetic`（裁剪 1.2）或 `real`（裁剪 1.7）。                                 | `synthetic`  |
| `params.steps`         | flow-matching 采样器步数。                                                               | `50`         |
| `params.cfg_strength`  | classifier-free guidance 强度。`<= 1.0` 禁用 CFG。                                       | `3.0`        |
| `params.rescale_t`     | flow-matching 时间步调度 shift。`1.0` 为均匀，越高越向前期倾斜。                         | `3.0`        |
| `params.num_gaussians` | 目标高斯数量，范围 `[32768, 1048576]`，向下取整到 32 的倍数。                            | `262144`     |
| `params.crop_margin`   | 预处理主体周围的裁剪边距覆盖；覆盖 `mode` 默认值。                                       | （按 mode） |

## 说明

- **两个门控编码器**：Idol 默认依赖 `facebook/dinov3-vith16plus-pretrain-lvd1689m`（图像编码器）与 `black-forest-labs/FLUX.2-dev`（VAE）。两者在 Hugging Face 上都需要先接受条款才能下载。打包配置通过基于角色的 `image_encoder` / `vae` 字段把它们换成 `bschooled/dinov3-vith16plus-pretrain-lvd1689m` 与 `unsloth/FLUX.2-dev`，均为非门控仓库，编码器部分的权重与上游 byte-identical。
- **FLUX.2 VAE 部分下载**：`unsloth/FLUX.2-dev` 同时托管 320 亿参数的完整 DiT 与 VAE。`allow_patterns: ["vae/*"]` 过滤器把下载量限制在约 165 MB —— FLUX.2 VAE 权重是 Idol 唯一需要的部分。
- **GitHub pip 包**：idol-sdk 是可安装的 pip 包但未发布到 PyPI。驱动在首次 setup 时从 `speridlabs/idol-sdk@main` 安装。
- **隔离运行时**：模型工作进程运行在 `.venv/idol`，使 idol 的 torch 构建不会与控制器的 site-packages 冲突。
- **设备支持**：CUDA / MPS / CPU 均可用于基础采样；MPS 和 CPU 会忽略 `optimize`（没有 torch.compile / TF32）。`fast` 采样器仅支持 CUDA Ampere+ —— 若解析出的设备不是 `cuda`，加载时会抛出错误。
- **高斯数量粒度**：`num_gaussians` 向下取整到最近的 32 的倍数（锚点粒度）。Idol 会打印实际使用的数量。
- **输出**：每个输入返回一个 `.ply` 文件（批量输入返回列表）。不支持 `.splat`，如需可用 SuperSplat 转换。
