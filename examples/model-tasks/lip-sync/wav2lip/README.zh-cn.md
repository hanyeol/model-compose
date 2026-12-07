# Lip Sync 模型任务示例

本示例演示如何通过 model-compose 内置的 lip-sync 任务，使用 Wav2Lip 将人脸视频的口型重新同步到驱动音频片段。

## 概述

本工作流提供本地 lip-sync 生成：

1. **本地 Wav2Lip 流水线**：端到端运行 S3FD 人脸检测器 + Wav2Lip 生成器，无需任何外部 API
2. **视频驱动的面部保留**：仅重新生成口部区域；每帧其余部分（身份、表情、头部姿态、背景）直接来自源视频
3. **自动人脸检测与平滑**：使用 S3FD 逐帧检测人脸，可选地在邻近帧之间平滑边界框以消除逐帧抖动
4. **自动模型管理**：首次运行时下载 Wav2Lip 生成器检查点；S3FD 检测器权重被放置在已安装的 Wav2Lip 包内，因此上游自身的 `load_url` 回退从不触发

## 准备

### 前置条件

- 已安装 model-compose 并加入 PATH
- 强烈推荐使用支持 CUDA 的 GPU；Apple Silicon (MPS) 可用但较慢；纯 CPU 推理对除极短片段外的内容过慢，几乎不可用
- 可以安装 `torch` 与 Wav2Lip 依赖链（`librosa`、`numba`、`opencv-python`、`soundfile`…）的 Python 环境——首次运行会自动安装

### 为何使用本地 Lip-Sync

与云端 lip-sync 服务不同，本地运行 Wav2Lip 可提供：

**本地处理的优点：**
- **隐私**：人脸视频和语音录音从不离开机器
- **成本**：没有按秒或按次渲染的 API 费用；同一片段可廉价地反复重新驱动
- **离线**：下载初始检查点后可脱机工作
- **流水线友好**：可与其他 model-compose 任务（上游 text-to-speech、下游 video-processor 等）优雅组合，构建端到端的语音替换流水线

**权衡：**
- **硬件要求**：生成器本身很小（约 200 MB 显存），但 S3FD 人脸检测主导整体运行时间，并从 GPU 中受益显著
- **非实时**：生成器预先消费整个音频 + 视频对；不支持流式输入
- **许可证**：Wav2Lip 权重仅以**非商业研究用途**发布

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/lip-sync/wav2lip
   ```

2. 无需额外环境配置——Wav2Lip 生成器检查点（`Wav2Lip_GAN.pth`）会在首次运行时从 Easy-Wav2Lip 发布镜像下载，并缓存到 `~/.cache/mindor/models/wav2lip/`。

3. 本示例在独立的 **virtualenv**（`.venv/wav2lip`）中运行模型 worker，以免 Wav2Lip 老旧的 `librosa`/`numba` 版本固定与控制器自身的 site-packages 冲突。该 venv 在首次运行时创建，之后复用。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动会拉取 Wav2Lip 源码、安装其 Python 依赖、下载 Wav2Lip 生成器检查点，并把 S3FD 检测器权重放入已安装的包中。控制器就绪前预计需要数分钟。

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 最小调用——将视频的口型重新同步到新的音频轨
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice"}'

   # 更快的预览（2 倍下采样）+ 关闭平滑
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "resize_factor": 2, "face_smoothing": false}'

   # 更宽的人脸裁剪，避免特写镜头下的下巴运动被截断
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "face_crop_scale": 0.2}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `video`（含清晰可见人脸的片段效果最佳）和 `audio` 片段（WAV/MP3）
   - 根据需要调整 `face_crop_scale`、`resize_factor`，或切换 `face_smoothing`
   - 点击 "Run Workflow" 按钮，返回一个 MP4

## 配置参考

### 组件字段

| 字段 | 描述 | 默认值 |
|------|------|--------|
| `task` | 必须为 `lip-sync`。 | — |
| `driver` | 必须为 `custom`。 | — |
| `family` | Lip-sync 模型系列。`wav2lip`、`latentsync` 或 `musetalk`（目前仅实现了 `wav2lip`）。 | — |
| `preset` | Wav2Lip 检查点变体：`wav2lip`（精度优化）或 `wav2lip-gan`（人脸更清晰）。 | `wav2lip-gan` |
| `model` | 检查点文件。留空则自动把 preset 对应的检查点下载到 `~/.cache/mindor/models/wav2lip/`。 | （源自 preset） |

### 动作字段

| 字段 | 描述 | 默认值 |
|------|------|--------|
| `video` | 要重新同步口型的源人脸视频（或视频列表/流）。 | — |
| `audio` | 口型所跟随的驱动音频片段（或片段列表）。 | — |
| `params.face_bounding_box` | 以像素表示、绕过人脸检测的固定人脸边界框 `(left, top, right, bottom)`。留空则逐帧检测。 | （无） |
| `params.face_crop_scale` | Columbia 风格的人脸裁剪尺度；每边按 `max(w,h)/2` 的该比例向外扩展，底部扩展两倍以把下巴纳入裁剪范围。 | `0.1` |
| `params.frame_crop_box` | 应用于输入帧的手动裁剪矩形 `(left, top, right, bottom)`；任一边为 `null` 表示保留该侧的帧边缘。 | （无） |
| `params.resize_factor` | 推理前对输入帧应用的下采样因子。更大的值以质量换速度。 | `1` |
| `params.face_smoothing` | 跨帧的人脸检测时间平滑；短片段或快速头部运动时应关闭。 | `true` |
| `params.face_detection_batch_size` | 每个 S3FD 人脸检测批次处理的帧数。 | `16` |
| `params.generator_batch_size` | 每个 Wav2Lip 生成器批次处理的样本数。 | `128` |
| `params.static` | 把第一帧作为整段音频的静态图像复用（照片对口型模式）。 | `false` |
| `params.frame_rate` | 输出视频帧率。留空时默认为源视频的帧率。 | （源 fps） |
| `batch_size` | 当两种输入都是列表或流时，每批处理的 `(video, audio)` 对数。 | `1` |
| `seed` | 用于复现的随机种子。留空则每次调用使用新样本。 | （无） |

## 注意事项

- **首次运行较慢**：控制器需要拉取 Wav2Lip 源码、安装依赖并下载两个检查点（生成器 + S3FD 检测器）。后续运行复用缓存的安装与模型文件。
- **人脸检测失败**：若 S3FD 在某帧中找不到人脸，工作流会抛出 "Face not detected in one of the frames"。可提供 `face_bounding_box` 跳过检测，或改用人脸更清晰、更大的视频。
- **静音区域的输出**：在音频安静处，由于梅尔频谱仍编码环境音调，口型仍会轻微运动。如需完全闭合的嘴部，请在上游裁掉静音。
- **音频长度**：若音频长于视频，则源帧循环填充时间轴；若较短，则视频被裁剪以匹配音频。若精确同步重要，请在上游预先对齐两者。
- **下采样有帮助**：在 CPU 或 MPS 上，设置 `resize_factor: 2` 可大致将推理时间减半，对于谈话头像镜头，视觉质量损失很小。
- **流水线组合**：与上游的 `text-to-speech` 搭配（将生成的语音作为 `audio` 送入），并在下游接 `video-processor`，即可构建完全本地的语音替换或配音流水线。
