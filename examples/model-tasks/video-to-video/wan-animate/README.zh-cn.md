# 视频到视频模型任务示例 (Wan 2.2 Animate)

本示例使用 **Wan 2.2 Animate**（预设 `animate-14b`）将驱动视频的运动重定向到参考角色上。提供一段驱动片段作为运动源，以及一张参考图像作为目标角色；管线从驱动片段中提取 2D 姿态和人体检测框，然后合成一段参考角色跟随所提取运动的新视频。它通过 model-compose 内置的 video-to-video 任务暴露。

## 概览

Wan-Animate 将三个阶段合并为一个声明式组件：

1. **姿态提取（预处理）**：YOLOv10 行人检测器按帧定位人体检测框，ViTPose-H 全身模型预测 2D 关键点。这些是必需的辅助检查点——没有它们就无法进行姿态重定向。
2. **可选的姿态重定向 / 角色替换**：`retarget_flag: true` 时，驱动骨架会调整到参考角色的身体比例。`replace_flag: true` 时，SAM2 分割驱动主体，DiT 生成器将其替换为参考角色（需要 `sam2_model` 字段）。`use_flux: true` 会额外调用 FLUX.1-Kontext 进行姿态编辑（需要 `flux_kontext_model`）。
3. **扩散生成**：Wan 2.2 Animate DiT (14B) 合成 77 帧片段（4n+1 约束）；驱动会串联多个片段以覆盖驱动视频的完整长度。

## 准备

### 前置条件

- 已安装 model-compose 并位于 PATH。
- CUDA 支持的 GPU。14B Animate 预设在 `cpu_offload: true`（示例默认）下需要 24 GB，不卸载需约 48 GB。H100 / H200 级可轻松不卸载运行；RTX 4090 (24 GB) 需要启用卸载。
- 基础检查点所需磁盘空间（DiT、T5 编码器、VAE 以及 `process_checkpoint/` 文件夹中的 pose/det ONNX 合计约 40-50 GB）；启用替换模式还需约 2.5 GB 存放 `sam2_hiera_large.pt`；启用姿态编辑还需约 24 GB 存放 FLUX.1-Kontext-dev。
- 可安装 `torch (>= 2.9, < 2.11)`、对应的 `flash-attn==2.8.3.post1` wheel、`diffusers`、`transformers`、`accelerate`、`opencv-python`、`imageio`、`decord` 和 `wan`（来自 Wan-Video GitHub 仓库）的 Python 环境——驱动首次运行时自动安装到 `.venv/wan`。

### 模型访问

Wan 2.2 Animate 权重位于 Hugging Face 的 `Wan-AI/Wan2.2-Animate-14B`，采用 Apache-2.0 许可——无门控。pose/det ONNX 文件就打包在同一仓库 (`process_checkpoint/` 子目录) 内；YAML 使用 `filename:` 挑选对应文件。若启用基于 FLUX 的姿态编辑，`black-forest-labs/FLUX.1-Kontext-dev` 受门控——需先接受许可并运行 `hf auth login`（或导出 `HF_TOKEN`）。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动将下载基础检查点与两个预处理 ONNX 文件。初次准备耗时较长；后续运行复用缓存分片。

2. **运行工作流：**
   ```bash
   # 最小调用——将一段舞蹈片段重定向到一张角色肖像上。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"video": "https://example.com/dance.mp4", "reference_image": "https://example.com/character.png"}}'

   # 启用角色替换模式（需在 YAML 中取消 `sam2_model` 的注释）。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"video": "@./driving.mp4", "reference_image": "@./target.png", "replace_flag": true, "seed": 42}}'
   ```

3. **打开 Web UI：**
   `http://localhost:8081` 提供 Gradio 表单来驱动同一工作流。

## 停止

```bash
model-compose down
```
