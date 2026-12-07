# SwinIR 图像超分辨率模型任务示例

此示例演示在 model-compose 中使用 SwinIR（Swin Transformer for Image Restoration）family 进行图像复原。同一骨干网络处理超分辨率、去噪和 JPEG 伪影去除 — 所需的任务按请求选择。

## 概述

SwinIR（Liang et al., ICCVW 2021）是用于像素级复原的 Swin Transformer。与基于 RRDB 的超分辨率器（`esrgan`、`real-esrgan`）相比：

1. **基于窗口的 attention** — 捕获长程依赖，而不仅是局部卷积上下文
2. **多任务骨干** — 一个架构，`real_sr`、`classical_sr`、`dn`（去噪）、`jpeg_car`（JPEG 伪影去除）的训练检查点
3. **擅长细结构** — 文字、头发、网格等 GAN 类超分可能产生幻觉的内容

对带噪声真实世界输入想要 GAN 式锐化效果时，Real-ESRGAN 通常更清晰；想要减少幻觉时，SwinIR 更合适。

## 准备工作

### 检查点未打包

此 family **不**自动下载默认检查点。从官方 release 中选择匹配任务 + 缩放的文件：

- Releases: https://github.com/JingyunLiang/SwinIR/releases
- 真实世界 x4: `003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth`
- 经典 x2: `001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth`
- 灰度去噪 (sigma 25): `005_colorDN_DFWB_s128w8_SwinIR-M_noise25.pth`

文件名编码了配置 — `_s64w8_` 表示 64 像素训练 patch 和 window-size 8。将 YAML 中的 `window_size` 和 `scale` 对齐到这些值。

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 torch、torchvision、basicsr、PIL 的 Python 环境（自动管理）
- 已下载的 SwinIR 检查点（见上）

## 如何运行

1. **将检查点放在 `model-compose.yml` 旁边（或编辑 `model.path`）：**
   ```bash
   wget https://github.com/JingyunLiang/SwinIR/releases/download/v0.0/003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth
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

## 任务变体

`action.params.task` 选择模型的工作内容 — 同一个检查点无法覆盖多个任务：

| 任务           | 功能                                | 典型 `scale` |
|----------------|-------------------------------------|--------------|
| `real_sr`      | 真实世界超分辨率                    | 2, 3, 4      |
| `classical_sr` | Bicubic degradation 超分辨率         | 2, 3, 4, 8   |
| `dn`           | 彩色/灰度去噪                       | 1            |
| `jpeg_car`     | JPEG 压缩伪影去除                   | 1            |

使用 `jpeg_car` 时，同时将 `params.jpeg_quality` 设置为检查点训练时的质量级别（10、20、30 或 40）。

## 自定义

### 基于分块的处理

高分辨率输入会耗尽 GPU 内存。降低 `tile_size` 或设为 `0` 以一次处理整张图：

```yaml
action:
  image: ${input.image as image}
  params:
    tile_size: 256
    tile_overlap: 32
```

### 经典 x2 超分

```yaml
component:
  model:
    provider: local
    path: ./001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth
  # scale 位于 action 中；无需组件 `scale:` 字段
action:
  image: ${input.image as image}
  params:
    task: classical_sr
    scale: 2
    window_size: 8
```

## 故障排除

1. **加载时找不到文件**：确认 `model.path` 相对于运行 `model-compose up` 的工作目录能正确解析
2. **state_dict 形状不匹配**：`window_size`、`scale` 和任务变体必须都与检查点文件名标签匹配
3. **大图上内存不足**：降低 `tile_size` 或先下采样输入
4. **输出看起来模糊**：对真实世界照片，经 GAN 训练的 Real-ESRGAN 通常更清晰；SwinIR 倾向于更少幻觉
