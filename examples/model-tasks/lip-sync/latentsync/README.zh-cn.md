# Lip Sync 模型任务示例 (LatentSync)

本示例演示如何通过 model-compose 内置的 lip-sync 任务，使用 LatentSync 让人脸视频的嘴部动作重新对齐到驱动音频片段。

## 概述

本工作流提供本地化的唇形同步生成，具有以下特性：

1. **本地 LatentSync 流水线**：无需任何外部 API，端到端运行 InsightFace + Whisper + Stable Diffusion VAE + UNet3D 技术栈
2. **基于视频的人脸保留**：仅重生成嘴部区域；每帧其余部分（身份、表情、头部姿态、背景）直接来自源视频
3. **两个发布变体**：`1.6` 以 512×512 渲染，画质最锐利；`1.5` 以 256×256 渲染，适合轻量级硬件更快推理
4. **基于扩散的采样**：带 classifier-free guidance 的 20–50 步 DDIM 产生比经典 Wav2Lip 生成器更清晰的嘴形，代价是推理时间更长
5. **自动模型管理**：首次运行时从 `ByteDance/LatentSync-1.6` 下载 LatentSync UNet；VAE 与 InsightFace `buffalo_l` 权重会在首次流水线加载时自动获取

## 准备

### 前置条件

- 已安装 model-compose 并加入 PATH
- 推荐使用具有 **至少 12GB 显存** 的 CUDA GPU 运行 1.6 的 512×512；1.5 的 256×256 约需 6GB
- 可安装 `torch==2.5.1`、`diffusers==0.32.2`、`insightface` 及 LatentSync 锁定其余依赖的 Python 环境——首次运行会自动安装

### 为什么使用本地唇形同步

与云端唇形同步服务不同，在本地运行 LatentSync 提供：

**本地处理的好处：**
- **隐私**：人脸视频与语音录音不离开本机
- **成本**：没有按秒或按次渲染的 API 费用；同一片段可以低成本重复驱动
- **离线**：初次下载检查点后可脱网工作
- **质量**：LatentSync 基于扩散的生成器产出的嘴部比经典基于 GAN 的唇形同步更清晰

**权衡：**
- **非实时**：20 步以上的扩散采样比一次性的 GAN 推理慢；中端 GPU 上短片段预计几分钟
- **显存**：float16 下的 512×512 约需 12GB 显存；更轻硬件请切到 `preset: 1.5`
- **许可证**：LatentSync 权重以 Apache 2.0 发布，但使用限制仍需查看模型卡

### 环境配置

1. 进入该示例目录：
   ```bash
   cd examples/model-tasks/lip-sync/latentsync
   ```

2. 无需额外的环境配置——LatentSync UNet 会在首次运行时从 Hugging Face 下载并自动缓存。VAE（`stabilityai/sd-vae-ft-mse`）和 InsightFace `buffalo_l` 人脸检测器会在流水线首次加载时下载。

3. 本示例将模型 worker 运行在专用 **virtualenv**（`.venv/latentsync`）中，使 LatentSync 固定的 torch 和 diffusers 版本不会与控制器自身的 site-packages 冲突。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动时控制器会拉取 LatentSync 源代码、安装其 Python 依赖，并下载若干检查点（LatentSync UNet 约 5GB、Whisper-tiny、VAE、InsightFace）。控制器报告 ready 前预计耗时数分钟并涉及数 GB 下载。

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 最小调用——把视频中的嘴重新对齐到新音轨
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice"}'

   # 更高质量渲染：更多去噪步数和更强的 guidance
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "inference_steps": 50, "guidance_scale": 2.0}'

   # 启用 DeepCache 的快速预览
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "enable_deepcache": true, "inference_steps": 20}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `video`（人脸清晰可见的片段最佳）和一个 `audio` 片段（WAV/MP3）
   - 根据需要调整 `inference_steps`、`guidance_scale`，或切换 `enable_deepcache`、`use_float16`
   - 点击 "Run Workflow" 按钮以获得返回的 MP4

## 配置参考

### 组件字段

| 字段 | 描述 | 默认值 |
|----------|----------------------------------------------------------------------------------------------------------|-------------------------------|
| `task`   | 必须为 `lip-sync`。 | — |
| `driver` | 必须为 `custom`。 | — |
| `family` | 唇形同步模型系列。`wav2lip`、`latentsync` 或 `musetalk`。 | — |
| `preset` | LatentSync 发布版本：`1.5`（256×256）或 `1.6`（512×512）。 | `1.6` |
| `model`  | UNet 快照。留空则按 preset 自动拉取对应 HuggingFace 仓库。 | `ByteDance/LatentSync-<preset>` |

### 动作字段

| 字段 | 描述 | 默认值 |
|--------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|-------------------|
| `video`                              | 要重新同步嘴部区域的源人脸视频（或视频 list/stream）。 | — |
| `audio`                              | 嘴部跟随其语音的驱动音频片段（或片段 list）。 | — |
| `params.inference_steps`             | DDIM 去噪步数；上游建议 20–50。 | `20` |
| `params.guidance_scale`              | Classifier-free guidance 系数；上游建议 1.0–3.0。 | `1.5` |
| `params.enable_deepcache`            | 启用 DeepCache 以牺牲一点质量换取约 2 倍加速。 | `false` |
| `params.use_float16`                 | 以 float16 运行流水线以降低内存和延迟。 | `true` |
| `params.frame_rate`                  | 输出视频帧率。未设置时默认为源视频帧率。 | (source fps) |
| `batch_size`                         | 当两个输入都是 list 或 stream 时每批处理的 `(video, audio)` 对数量。 | `1` |
| `seed`                               | 随机种子以保证可复现。未设置时使用上游固定种子 (1247)。 | (none) |

## 注意事项

- **首次运行较慢**：控制器必须拉取 LatentSync 源码、安装依赖并下载多个检查点（LatentSync UNet 约 5GB、VAE、Whisper、InsightFace）。后续运行会复用缓存的安装与模型文件。
- **人脸检测失败**：LatentSync 使用 InsightFace 的 `buffalo_l` 做检测和关键点对齐。如果找不到人脸，流水线会报错。请使用更清晰、更大且更正面的视频。
- **推理速度**：512×512 的 20 步耗时约为 256×256 的 2 倍；DeepCache 以轻微的质量下降为代价把时间减半。中端 GPU 上短片段预计几分钟。
- **Guidance scale**：较高（2–3）会产生更明显的嘴部动作，但可能显得夸张；1.5 是均衡默认值。
- **v1.5 vs v1.6**：1.6 是当前默认版本，提供更锐利的 512×512 输出。若源素材本来就是 256p 或显存吃紧，请使用 1.5。
- **流水线组合**：上游搭配 `text-to-speech`（把生成的语音作为 `audio` 输入），下游搭配 `video-processor`，即可构建完全本地的声音替换或配音流水线。
