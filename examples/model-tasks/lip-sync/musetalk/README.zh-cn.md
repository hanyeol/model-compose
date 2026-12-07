# Lip Sync 模型任务示例 (MuseTalk)

本示例演示如何通过 model-compose 内置的 lip-sync 任务，使用 MuseTalk 让人脸视频的嘴部动作重新对齐到驱动音频片段。

## 概述

本工作流提供本地化的唇形同步生成，具有以下特性：

1. **本地 MuseTalk 流水线**：无需任何外部 API，端到端运行 InsightFace + Whisper + VAE + UNet 技术栈
2. **基于视频的人脸保留**：仅重生成嘴部区域；每帧其余部分（身份、表情、头部姿态、背景）直接来自源视频
3. **两个发布变体**：`v15` 使用 parsing-mask 融合以获得更柔和的边缘；`v1` 暴露 `bbox_shift` 旋钮用于手动调整嘴部区域
4. **自动模型管理**：首次运行时从 `TMElyralab/MuseTalk` 下载 MuseTalk 自带的 UNet；辅助快照（VAE、whisper-tiny、DWPose、face-parse-bisent、torchvision ResNet18）会自动获取到已安装包的 `models/` 目录

## 准备

### 前置条件

- 已安装 model-compose 并加入 PATH
- 强烈建议使用具备 CUDA 能力的 GPU；Apple Silicon（MPS）可用但较慢；纯 CPU 推理除短片段外几乎不可用
- 可安装 `torch` 及 MuseTalk 依赖链（`diffusers==0.30.2`、`transformers==4.39.2`、`librosa`、`opencv-python` 等）的 Python 环境——首次运行会自动安装

### 为什么使用本地唇形同步

与云端唇形同步服务不同，在本地运行 MuseTalk 提供：

**本地处理的好处：**
- **隐私**：人脸视频与语音录音不离开本机
- **成本**：没有按秒或按次渲染的 API 费用；同一片段可以低成本重复驱动
- **离线**：初次下载检查点后可脱网工作
- **流水线友好**：可与其他 model-compose 任务（上游 text-to-speech、下游 video-processor 等）干净组合，构建端到端声音替换流水线

**权衡：**
- **硬件要求**：v1.5 在 256×256 下约需 8GB 显存；人脸检测与解析会额外占用内存
- **非实时**：生成器需要一次性消耗完整的音频 + 视频对；不支持流式输入
- **许可证**：MuseTalk 权重以研究专用许可证发布——商用前请审查上游条款

### 环境配置

1. 进入该示例目录：
   ```bash
   cd examples/model-tasks/lip-sync/musetalk
   ```

2. 无需额外的环境配置——MuseTalk UNet 会在首次运行时从 Hugging Face 下载并自动缓存。VAE（`stabilityai/sd-vae-ft-mse`）、Whisper-tiny（`openai/whisper-tiny`）、DWPose（`yzd-v/DWPose`）与 face-parse-bisent（`vivym/face-parsing-bisenet`）快照会在流水线首次加载时下载到已安装的 MuseTalk 包的 `models/` 目录。

3. 本示例将模型 worker 运行在专用 **virtualenv**（`.venv/musetalk`）中，使 MuseTalk 旧版的 `diffusers`/`transformers` 固定版本不会与控制器自身的 site-packages 冲突。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```
   > 首次启动时控制器会拉取 MuseTalk 源代码、安装其 Python 依赖并下载若干检查点（UNet、VAE、Whisper、DWPose、face-parse-bisent）。控制器报告 ready 前预计耗时数分钟并涉及数 GB 下载。

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 最小调用——把视频中的嘴重新对齐到新音轨
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice"}'

   # 使用 `neck` parsing mask 拓宽融合区域（v15）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "parsing_mode": "neck", "face_crop_scale": 0.15}'

   # 使用 float16 的更快预览
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "use_float16": true, "generator_batch_size": 16}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传 `video`（人脸清晰可见的片段最佳）和一个 `audio` 片段（WAV/MP3）
   - 根据需要调整 `parsing_mode`、`face_crop_scale`、`bbox_shift`、`generator_batch_size`，或切换 `use_float16`
   - 点击 "Run Workflow" 按钮以获得返回的 MP4

## 配置参考

### 组件字段

| 字段 | 描述 | 默认值 |
|----------|----------------------------------------------------------------------------------------------------------|------------------|
| `task`   | 必须为 `lip-sync`。 | — |
| `driver` | 必须为 `custom`。 | — |
| `family` | 唇形同步模型系列。`wav2lip`、`latentsync` 或 `musetalk`。 | — |
| `preset` | MuseTalk 发布版本：`v1`（bbox_shift 调参）或 `v15`（基于 parsing 的融合）。 | `v15` |
| `model`  | UNet 快照。留空则从 `TMElyralab/MuseTalk` 自动拉取 preset 对应的子目录。 | (from preset) |

### 动作字段

| 字段 | 描述 | 默认值 |
|--------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|-------------------|
| `video`                              | 要重新同步嘴部区域的源人脸视频（或视频 list/stream）。 | — |
| `audio`                              | 嘴部跟随其语音的驱动音频片段（或片段 list）。 | — |
| `params.parsing_mode`                | 用于融合的人脸解析区域（仅 v15）：`jaw`（最紧）、`neck`（最宽）、`raw`（默认人脸区域）。 | `jaw` |
| `params.face_crop_scale`             | Columbia 风格的人脸裁剪比例；底部按 `2 * max(w,h)/2 * scale` 延伸以把下巴纳入裁剪（仅 v15）。 | `0.08` |
| `params.left_cheek_width` / `right_cheek_width` | parsing mask 使用的脸颊宽度（仅 v15）。 | `90` |
| `params.bbox_shift`                  | 对检测到的人脸边界框施加的垂直偏移（像素；仅 v1）。 | `0` |
| `params.audio_padding_length_left` / `right` | 每个窗口两侧填充的音频特征帧数。 | `2` |
| `params.generator_batch_size`        | 每批 MuseTalk 生成器处理的样本数。 | `8` |
| `params.use_float16`                 | 以 float16 运行流水线以降低内存和延迟。 | `false` |
| `params.frame_rate`                  | 输出视频帧率。未设置时默认为源视频帧率。 | (source fps) |
| `batch_size`                         | 当两个输入都是 list 或 stream 时每批处理的 `(video, audio)` 对数量。 | `1` |
| `seed`                               | 随机种子以保证可复现。未设置时每次调用都产生新样本。 | (none) |

## 注意事项

- **首次运行较慢**：控制器必须拉取 MuseTalk 源码、安装依赖并下载多个检查点。后续运行会复用缓存的安装与模型文件。
- **人脸检测失败**：若某一帧中 MuseTalk 找不到人脸，该帧会被跳过；若完全检测不到任何人脸，工作流会报错。请使用更清晰、更大且更正面的视频。
- **音频长度**：若音频比视频长，源帧会以乒乓方式播放（正向，反向，正向，...）填充时间轴；若较短，则视频被裁剪以匹配。对精确同步要求高时，请在上游预先对齐两者。
- **Parsing 模式**：在 v15 下，`jaw` 产生最紧的融合（最适合单个移动的人脸）；`neck` 把掩码拓宽到包含颈部（更适合下巴相对静止颈线移动的情况）；`raw` 完全跳过脸颊侵蚀细化。
- **v1 vs v15**：v15 是更新、质量更高的默认版本。仅在某些 v15 处理不佳的特定素材上需要 `bbox_shift` 时才使用 v1。
- **流水线组合**：上游搭配 `text-to-speech`（把生成的语音作为 `audio` 输入），下游搭配 `video-processor`，即可构建完全本地的声音替换或配音流水线。
