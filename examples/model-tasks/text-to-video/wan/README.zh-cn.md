# 文本到视频模型任务示例 (Wan 2.2)

本示例使用 Wan-Video 发布的开源权重视频扩散模型 **Wan 2.2** 从文本提示生成一段短片。它通过 model-compose 内置的 text-to-video 任务暴露。

## 概览

Wan 2.2 将 T5 文本编码器与以 24 fps、1280x720 训练的 14B DiT 视频主干配对。本示例将其组织为本地声明式工作流：

1. **本地扩散管线**：端到端运行 Wan-Video 上游 `wan.WanT2V` / `wan.WanTI2V` 管线——无外部 API。
2. **预设驱动的检查点**：`preset: t2v-a14b` (14B) 用于高保真；切换到 `preset: ti2v-5b` (5B) 可获得支持文本 + 图像双重条件化的轻量检查点。
3. **24 GB 配方**：`cpu_offload: true` 启用 Wan 管线组合的 DiT 卸载 + T5 驻留 CPU + dtype 转换配方，是将 14B 模型装入 24 GB 消费级板所必需。

## 准备

### 前置条件

- 已安装 model-compose 并位于 PATH。
- CUDA 支持的 GPU。14B A14B 预设在 `cpu_offload: true`（示例默认）下需要 24 GB，不卸载需约 48 GB。H100 级可轻松不卸载运行；RTX 4090 (24 GB) 需要启用卸载。H200 可装下完整管线。
- 足够的磁盘空间存放检查点（依预设而定，DiT、T5 编码器和 VAE 分片合计约 30-60 GB）。
- 可安装 `torch (>= 2.9, < 2.11)`、对应的 `flash-attn==2.8.3.post1` wheel、`diffusers`、`transformers`、`accelerate`、`imageio`、`decord` 和 `wan`（来自 Wan-Video GitHub 仓库）的 Python 环境——驱动首次运行时自动安装到 `.venv/wan`。
- 当你的平台找不到预构建 wheel 时，需要 C/C++ 工具链编译 `flash-attn`。

### 模型访问

Wan 2.2 权重位于 Hugging Face 的 `Wan-AI/Wan2.2-T2V-A14B`（5B 预设为 `Wan-AI/Wan2.2-TI2V-5B`），采用 Apache-2.0 许可——无门控。如果在中国境内希望更快下载，可镜像仓库或将 `model:` 指向本地路径。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动将从 Hugging Face 下载检查点。初次准备耗时较长；后续运行复用缓存分片。

2. **运行工作流：**
   ```bash
   # 最小调用——以默认值生成一段电影化短片。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "a quiet alleyway at dusk, warm neon reflections on wet pavement, slow dolly in"}}'

   # 固定种子并请求更长的片段。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "waves crashing on a rocky coast, overcast sky, slow-motion spray", "num_frames": 121, "seed": 42}}'
   ```

3. **打开 Web UI：**
   `http://localhost:8081` 提供 Gradio 表单来驱动同一工作流。

## 切换预设

示例默认 `preset: t2v-a14b`。要使用更小的文本 + 图像变体，请更新组件：

```yaml
component:
  # ...
  family: wan
  preset: ti2v-5b
  model:
    provider: huggingface
    repository: Wan-AI/Wan2.2-TI2V-5B
```

5B 预设以少量保真损失为代价将 VRAM 和每段耗时减半，并接受输入图像以进行文本 + 图像双重条件化。

## 停止

```bash
model-compose down
```
