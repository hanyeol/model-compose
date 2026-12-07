# ESRGAN 图像超分辨率模型任务示例

此示例演示通过 model-compose 的 image-upscaling 任务使用原始 ESRGAN（RRDB-Net）模型进行图像超分辨率。ESRGAN 是 Real-ESRGAN 的前身，最适合用于干净的输入源。

## 概述

ESRGAN（Enhanced Super-Resolution GAN，Wang et al., ECCVW 2018）引入了 RRDB（Residual-in-Residual Dense Block）骨干网络，至今仍是 Real-ESRGAN 的底层架构。原模型以干净的 degradation 管线训练，在以下场景表现出色：

1. **干净的影棚照片** — 无压缩伪影
2. **渲染帧** — 游戏截图、3D 渲染、UI 截图
3. **高码率视频静止帧**

对于带噪声、压缩严重或真实世界的输入，请使用 `real-esrgan` 兄弟示例 — 它以涵盖 JPEG 伪影、传感器噪声和模糊的合成 degradation 重新训练了相同的 RRDB 骨干网络。

## 准备工作

### 检查点未打包

此 family **不**自动下载默认检查点。原作者发布的权威 ESRGAN 权重：

- **文件**：`RRDB_ESRGAN_x4.pth`
- **来源**：https://github.com/xinntao/ESRGAN/releases
- **备选**：`RRDB_PSNR_x4.pth` — 以 PSNR 为导向的检查点；更平滑但感知锐度较低

将文件下载到此目录（或任意位置），然后：

- 将 `model.path` 指向本地文件（如随附 YAML 所示），或
- 将其托管到 HuggingFace 仓库并改用 `provider: huggingface` + `repository` + `filename`

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 torch、torchvision、basicsr、PIL 的 Python 环境（自动管理）
- 已下载的 ESRGAN 检查点（见上）

## 如何运行

1. **将检查点放在 `model-compose.yml` 旁边：**
   ```bash
   # 示例：使用原始发布版本
   wget https://github.com/xinntao/ESRGAN/releases/download/v0.0/RRDB_ESRGAN_x4.pth
   ```

2. **启动服务：**
   ```bash
   model-compose up
   ```

3. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"
   ```

   **使用 Web UI：**打开 http://localhost:8081，上传图像，点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/your/low-resolution-image.jpg"}'
   ```

## 组件详情

- **架构**：RRDB-Net（23 个 residual-in-residual dense block，64 个基础特征）
- **缩放**：4x（必须与检查点匹配 — x2 和 x8 变体存在，需要改 `scale`）
- **输入/输出**：任意分辨率的 RGB 图像；输出尺寸 = `scale * input`

## 自定义

### 基于分块的处理

大图会超过 GPU 内存。启用分块以限制峰值显存：

```yaml
action:
  image: ${input.image as image}
  params:
    tile_size: 512       # 0 = 一次处理整张图
    tile_pad_size: 10    # 每个分块的 reflect padding 用来掩盖缝隙
```

### 半精度

在 CUDA 上将 GPU 内存减半并使吞吐量大约翻倍，几乎看不到质量损失：

```yaml
action:
  image: ${input.image as image}
  params:
    half_precision: true
```

### 不同缩放因子

通过将组件的 `scale` 字段与检查点对齐来使用 2x 权重：

```yaml
component:
  model:
    provider: local
    path: ./RRDB_ESRGAN_x2.pth
  scale: 2
```

`scale` 与检查点不匹配会在加载时以 `state_dict` 形状错误失败。

## 故障排除

1. **加载时找不到文件**：确认 `model.path` 相对于运行 `model-compose up` 的目录能正确解析
2. **内存不足**：降低 `tile_size`、启用 `half_precision` 或先对输入下采样
3. **state_dict 形状不匹配**：`scale` 必须与检查点匹配（x2 vs x4 vs x8）
4. **压缩的 JPEG 在超分后看起来更糟**：切换到 `real-esrgan` 兄弟示例 — ESRGAN 会放大 Real-ESRGAN 专门训练去抑制的伪影
