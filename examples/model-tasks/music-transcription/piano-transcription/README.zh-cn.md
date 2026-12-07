# Piano Transcription 示例

本示例使用 ByteDance 的 "High-resolution Piano Transcription" 模型 (ICASSP 2021) 将钢琴录音转写为音符事件与 MIDI 文件，通过 model-compose 的 `music-transcription` 任务（`piano-transcription` 家族）运行。该模型专门为独奏钢琴音频调优，同时支持音符 onset/offset 检测与延音踏板识别。

## 概述

- **家族**: `piano-transcription`（custom 驱动）
- **模型**: ByteDance high-resolution piano transcription (`note_F1=0.9677_pedal_F1=0.9186.pth`)
- **上游**: PyPI 上的 [`piano_transcription_inference`](https://github.com/bytedance/piano_transcription)
- **输入**: 钢琴音频（ffmpeg 可读的任意格式）；内部重采样为 16 kHz 单声道
- **输出**: MIDI 文件 + 音符事件 + 时长元数据
- **许可证**: Apache-2.0

## 模型准备（自动）

`piano_transcription_inference` 默认通过调用 `wget` 下载检查点，因此在没有 `wget` 的平台（macOS 默认）或 Zenodo 拒绝默认 User-Agent 时会失败。驱动在此做了规避：首次运行时直接以程序型 User-Agent 从 Zenodo 下载 `note_F1=0.9677_pedal_F1=0.9186.pth`，并缓存到 model-compose 的模型缓存目录。无需手动下载。

## 准备

- 已安装 model-compose 并加入 PATH
- 强烈建议使用 GPU（CUDA 或 Apple Silicon MPS）；CPU 也能跑，但处理整段音频慢 10-30 倍
- 4 GB 以上 RAM / VRAM 余量
- `piano_transcription_inference`、`torch`、`audioread`、`numpy`、`soxr` 会在首次运行时自动拉取

## 运行方式

启动控制器：

```bash
model-compose up
```

转写钢琴录音：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/piano.wav" \
  -F 'input={"audio": "@audio"}' \
  --output transcription-response.json
```

或打开 http://localhost:8081 的 Gradio 界面，上传音频并查看返回的 MIDI / notes / duration。

## 工作流

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `audio` | audio (文件) | 是 | - | 待转写的钢琴录音 |
| `return_midi` | boolean | 否 | `true` | 响应中包含渲染后的 MIDI |
| `return_notes` | boolean | 否 | `true` | 包含每个音符事件 (onset, offset, pitch, velocity) |
| `return_metadata` | boolean | 否 | `true` | 包含处理元数据 (duration) |

输出字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `midi` | file (audio/midi) | 转写后的 MIDI；含延音踏板事件 |
| `notes` | json | `{start_time, end_time, pitch, velocity}` 列表（velocity 归一化到 0.0-1.0） |
| `duration` | number | 输入音频时长（秒） |

## 提示

- 该模型**仅适用于独奏钢琴**。遇到其他乐器或人声/鼓的混音时 F1 会大幅下降；通用多声部转写请使用姐妹示例 `game` 或 `basic-pitch`。
- 阈值（`onset_threshold`、`offset_threshold`、`frame_threshold`、`pedal_offset_threshold`）默认使用论文公开值。想捕捉更轻的音符时调低 `onset_threshold`；想降低踏板共振造成的误检则调高。
- 返回的 MIDI 已经编码了延音踏板事件，用软音源重新渲染可以保持原始踏板。
- `notes` 中的 velocity 已归一化到 0.0-1.0（原始 MIDI 值除以 128）。自行写入 MIDI 时需要乘以 127。
