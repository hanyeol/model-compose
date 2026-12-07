# HAT 图像放大模型任务示例

此示例演示如何使用 HAT（Hybrid Attention Transformer，混合注意力变换器）ONNX 超分辨率模型与 model-compose 内置的 `image-upscaling` 任务，提供完全离线的高质量基于变换器的图像放大功能。

## 概述

此工作流提供本地图像放大功能，包括：

1. **ONNX 硬件加速**：通过 `onnxruntime` 运行 HAT 变换器模型，并自动选择 CoreML / CUDA / DirectML / CPU provider
2. **基于变换器的超分辨率**：HAT 在每一步注意力中激活的像素数多于基于 CNN 的放大器，以更多计算成本换取比 ESRGAN 系列更锐利的纹理
3. **自动模型管理**：首次使用时自动下载和缓存 ONNX 权重
4. **无外部 API**：首次下载后完全离线处理图像
5. **自动分块**：驱动程序读取 ONNX 导出的静态输入形状并据此分块，因此可以处理任意输入尺寸

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 运行 HAT 的足够系统资源（推荐：8GB+ RAM，首选 GPU，但 CPU 也可工作）
- 可用的 `onnxruntime` 发行版（首次使用时自动安装）

### 为什么选择 HAT 而非 ESRGAN 系列

HAT 比 Real-ESRGAN 慢，但通常在自然照片上生成更细致的纹理细节和更少的"绘画感"伪影。当视觉质量比吞吐量更重要时选择 HAT；当需要速度时选择 Real-ESRGAN。

**HAT 的优势：**
- **纹理保真度**：混合自注意力保留了 Real-ESRGAN 倾向于平滑掉的高频细节
- **减少 GAN 伪影**：变换器注意力在文本、线条画和建筑场景上产生更干净的边缘
- **跨内容类型稳定**：自然照片、截图和插图都能受益，无需切换模型

**权衡：**
- **推理较慢**：注意力比 Real-ESRGAN 中的卷积骨干网络更重
- **每个导出的固定输入形状**：ONNX 图的输入输出尺寸是固定的（例如 Maho 的 x4 导出为 192×192 → 768×768）；大图像自动分块
- **不支持 fp16**：使用 fp16 运行模型会产生 NaN 像素；只有 fp32 是安全的
- **更高的内存使用**：每块的内存使用量高于基于 CNN 的放大器

### 环境配置

1. 导航到此示例目录：
   ```bash
   cd examples/model-tasks/image-upscaling/hat
   ```

2. 无需额外的环境配置 - 模型和依赖项会自动管理。

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入您的输入参数
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run image-upscaling-hat --input '{"image": "/path/to/your/low-resolution-image.jpg"}'
   ```

## 组件详情

### HAT 放大模型组件（默认）
- **类型**：具有 `image-upscaling` 任务、`custom` driver、`hat` family 的 Model 组件
- **目的**：本地基于变换器的图像超分辨率
- **模型**：`MahoCommerce/Real_HAT_GAN_sharper-ONNX`（`onnx/model.onnx`，约 161 MB）
- **架构**：HAT（Hybrid Attention Transformer）— 通道 + 窗口注意力混合
- **功能**：
  - Scale 和分块大小从 ONNX 图中自动读取；无需手动配置
  - 对任意输入尺寸进行带边界填充的自动分块
  - 自动 ONNX provider 选择（Apple Silicon 上为 CoreML，其他平台为 CUDA / DirectML / CPU）
  - 自动模型下载和缓存

### 模型信息：HAT Sharper

- **开发者**：Xiangyu Chen、Xintao Wang、Jiantao Zhou、Yu Qiao、Chao Dong（XPixelGroup）
- **ONNX 导出**：MahoCommerce — fp32，opset 17，静态 1×3×192×192 输入 → 1×3×768×768 输出（4 倍）
- **优势**：文本、线条画、自然纹理；保留 GAN 放大器平滑掉的细节
- **输入/输出**：RGB 图像，保持宽高比
- **许可证**：Apache 2.0（模型和 ONNX 导出）

## 工作流详情

### "Upscale Image with HAT" 工作流（默认）

**描述**：使用 HAT 超分辨率变换器增强图像分辨率。

#### Job 流程

此示例使用简化的单组件配置，无显式 job。

```mermaid
graph TD
    %% 默认 job（隐式）
    J1((默认<br/>job))

    %% 组件
    C1[HAT 放大模型<br/>组件]

    %% Job 到组件连接
    J1 -.-> C1
    C1 -.-> |放大后的图像| J1

    %% 输入/输出
    Input((输入)) --> J1
    J1 --> Output((输出))
```

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| `image` | image | 是 | - | 要放大的输入图像文件（JPEG、PNG 等） |

#### 输出格式

| 字段 | 类型 | 描述 |
|------|------|------|
| - | image | 按 ONNX 导出的原生 scale 放大后的图像（Maho 导出为 4 倍）|

## 系统要求

### 最低要求
- **RAM**：8GB（大输入推荐 16GB+）
- **VRAM**：4GB GPU 内存（可选；CPU 也可工作，只是较慢）
- **磁盘空间**：模型存储和缓存需要 2GB+
- **CPU**：多核处理器（推荐 4+ 核）
- **互联网**：仅初次模型下载时需要

### 性能说明
- 首次运行下载 ONNX 权重（~161 MB）
- 模型加载需要几秒钟，取决于硬件
- GPU / CoreML provider 显著加速推理
- 处理时间随分块数量增加（大约输入宽 × 高 / tile_size²）
- 分块大小由 ONNX 导出的静态输入形状决定

## 自定义

### 分块 Padding

较大的 padding 可减少分块间的接缝伪影，但会增加推理调用次数。默认值（`tile_pad_size: 24`）是 HAT 窗口大小 16 的安全平衡点。

```yaml
action:
  image: ${input.image as image}
  params:
    tile_pad_size: 32
```

### 使用不同的 ONNX 导出

如果您自行导出 HAT（例如从 `Real_HAT_GAN_sharper.pth`）且导出使用了不同的输入维度或不同的 scale factor，请将结果 `.onnx` 托管在 HuggingFace 上，或使用 `provider: local` 指向磁盘上的文件。驱动程序会自动从 ONNX 图中读取分块大小和 scale。保持 fp32 — HAT 在 fp16 中数值不稳定。

## 故障排除

### 常见问题

1. **NaN 输出或黑色图像**：您正在运行 HAT 的 fp16 导出。请使用上述 fp32 导出。
2. **Shape 推断失败**：确认您的 ONNX 导出的输入输出具有静态空间维度（不能开启 dynamic axes）。
3. **内存不足**：减小 `tile_pad_size` 或处理较小的输入。GPU VRAM 通常是瓶颈。
4. **模型下载失败**：检查互联网连接、磁盘空间和 HuggingFace 访问权限。
5. **处理缓慢**：确认硬件加速 provider 已激活。运行时日志会在模型加载时打印所选的 provider。

## 与基于 API 的解决方案比较

| 功能 | 本地 HAT | 云端增强 API |
|------|---------|-------------|
| 隐私 | 完全隐私 | 图像发送到服务提供商 |
| 成本 | 仅硬件成本 | 按图像定价 |
| 延迟 | 取决于硬件 | 网络 + 处理延迟 |
| 可用性 | 可离线使用 | 需要互联网 |
| 质量控制 | 一致的结果 | 质量不稳定 |
| 批量处理 | 无限制 | 速率受限 |
| 自定义 | 模型选择、参数 | API 选项有限 |
| 设置复杂度 | 需要模型下载 | 仅需 API 密钥 |
| 文件大小限制 | 受硬件限制 | API 限制 |

## 高级用法

### 在一个工作流中比较 HAT 和 Real-ESRGAN
```yaml
workflow:
  title: 并排放大
  jobs:
    - id: hat
      component: hat-upscaler
      input:
        image: ${input.image}
    - id: real-esrgan
      component: real-esrgan-upscaler
      input:
        image: ${input.image}
```

### 多阶段增强流水线
```yaml
workflows:
  - id: photo-restoration
    jobs:
      - id: upscale
        component: hat-upscaler
        input:
          image: ${input.image}
      - id: denoise
        component: image-denoiser
        input:
          image: ${upscale.output}
```
