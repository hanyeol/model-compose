# LDSR 图像超分辨率模型任务示例

此示例演示在 model-compose 中使用 LDSR（Latent Diffusion Super-Resolution）family 进行基于扩散的图像超分辨率。与单程超分辨率器不同，LDSR 在潜空间中运行去噪扩散过程。

## 概述

LDSR 出自 latent diffusion 论文（Rombach et al., 2022），由 HuggingFace `diffusers` 库作为 `LDMSuperResolutionPipeline` 分发。与本目录中的兄弟示例对比：

1. **纹理比 GAN/transformer 超分器更丰富** — 细节自然出现，而非幻觉或糊化
2. **随机性** — 不同 seed 产生不同输出
3. **慢** — 每张图像需要数十步采样；GPU 上几秒，CPU 上几分钟
4. **固定 4x** — 公开的 OpenImages 检查点是 4x，目前未发布其他缩放

若在意延迟，请选 `real-esrgan` 或 `swinir`。若质量比速度重要，请选 LDSR。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 torch、diffusers、PIL 的 Python 环境（自动管理）
- 首次运行需要互联网访问（模型下载，~2 GB）
- 建议使用 CUDA GPU；CPU 可用但每张图需要几分钟

### 模型权重

| 文件                                         | 大小   | 来源                                      |
|----------------------------------------------|--------|-------------------------------------------|
| `CompVis/ldm-super-resolution-4x-openimages` | ~2 GB  | 从 HuggingFace 自动下载                   |

检查点缓存到标准 HuggingFace 缓存目录。

## 如何运行

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 默认（100 步）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"

   # 更少步数（更快、质量稍差）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg" \
     -F "input={\"inference_steps\": 50}"
   ```

   **使用 Web UI：**打开 http://localhost:8081，上传图像，可选调整 `inference_steps` 与 `seed`，点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/your/low-resolution-image.jpg", "inference_steps": 50}'
   ```

## 组件详情

- **架构**：Latent diffusion U-Net + VAE decoder（`diffusers.LDMSuperResolutionPipeline`）
- **缩放**：4x（由公开检查点固定）
- **输入**：GPU 可容纳的任意分辨率 RGB 图像；输出 = `4 * input`
- **确定性**：设置 `seed` 以可复现；省略则每次调用生成新的样本

## 自定义

### 更少步数以加快迭代

LDSR 在最终运行时约 100 步效果最好，但 25-50 步对预览已足够：

```yaml
action:
  image: ${input.image as image}
  params:
    inference_steps: 25
```

### 随机采样

DDIM `eta` 控制注入噪声量；0.0 为确定性，1.0 为完全随机。中间值提供柔和的风格变化：

```yaml
action:
  image: ${input.image as image}
  params:
    eta: 0.3
```

### 先下采样

`downsample_method` 参数允许在超分前预先缩小输入 — 当输入已大于模型有效感受野时有用：

```yaml
action:
  image: ${input.image as image}
  params:
    downsample_method: bicubic
```

## 故障排除

1. **首次运行非常慢或看似卡住**：检查点约 2 GB，首次使用时下载。后续运行从本地 HuggingFace 缓存加载。
2. **GPU 内存不足**：降低输入分辨率（LDSR 的 VAE 随之二次增长），或降低 `inference_steps` 以减小峰值缓冲
3. **相同输入每次输出都不同**：将 `seed` 设为固定整数以可复现
4. **CPU 运行慢得难以忍受**：切换到 `real-esrgan` 或 `swinir` — LDSR 的扩散循环在 CPU 上除缩略图之外不实用
