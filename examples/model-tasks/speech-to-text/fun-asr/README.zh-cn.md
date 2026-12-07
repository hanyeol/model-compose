# Fun-ASR 语音识别示例

本示例使用阿里巴巴通义实验室 [FunAudioLLM](https://github.com/FunAudioLLM) 的 Fun-ASR 栈进行语音转写，通过 model-compose 的 `speech-to-text` 任务（`fun-asr` 家族）运行。Fun-ASR 将多语种 ASR 模型与可选的 VAD（`fsmn-vad`）和标点（`ct-punc`）模型一同打包；启用它们后即可返回句子级时间戳。

## 概述

- **家族**: `fun-asr`（custom 驱动）
- **默认模型**: `FunAudioLLM/Fun-ASR-MLT-Nano-2512`（多语言 "Nano"；支持中文、英文及 30+ 种其他语言）
- **辅助模型**: `fsmn-vad`（语音活动检测）、`ct-punc`（标点 + 句子切分）
- **许可证**: Apache-2.0（检查点托管在 HuggingFace 的 FunAudioLLM 组织下）

## 准备

- 已安装 model-compose 并加入 PATH
- `funasr>=1.3.26`、`torch`、`torchaudio`、`numpy`、`soxr` 会在首次运行时自动安装
- 长音频推荐使用 GPU；短片段 CPU 也足够
- 首次运行会从 HuggingFace Hub 下载 Fun-ASR 检查点以及 VAD、标点子模型

## 运行方式

启动控制器：

```bash
model-compose up
```

转写音频文件（自动检测语言）：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/speech.wav" \
  -F 'input={"audio": "@audio"}'
```

显式指定 ISO 语言代码并开启句子级时间戳：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/speech.wav" \
  -F 'input={"audio": "@audio", "language": "en", "return_timestamps": true}'
```

或打开 http://localhost:8081 的 Gradio 界面上传音频。

## 工作流

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `audio` | audio (文件) | 是 | - | 需要转写的音频 |
| `language` | text | 否 | auto | ISO 语言代码 (`en`、`ko`、`ja`、`zh`、...)；驱动会映射为 Fun-ASR 内部的中文语种名 |
| `return_timestamps` | boolean | 否 | `false` | 返回句子级时间戳而非整段文本 |

输出：

| 字段 | 类型 | 说明 |
|------|------|------|
| `transcription` | text | 转写文本；`return_timestamps=true` 时为句子级片段列表 |

## 提示

- 传入工作流的语言代码为 ISO-639-1（`en`、`ko`、`ja`、`zh`、`vi`、`th` 等）。驱动会将其映射为 Fun-ASR 内部使用的中文语种名（如 `en` -> `英文`）。如需支持更多语言，请扩展 Fun-ASR 驱动中的映射表。
- 仅当启用标点模型（`model-compose.yml` 中 `punctuation: true`）时，才会返回句子级时间戳；关闭时只返回整段的一条片段。
- 反向文本规范化（`inverse_text_normalization: true`）会把口语形式的数字/日期转为书面形式（例如 "twenty five" -> "25"）。若需保留口语原文，请关闭它。
- `span`（限制解码时间范围）在此驱动中**不支持**。如需裁剪，请预先对音频做剪辑或转码。
- 如需 token 级流式/实时增量输出，请使用姐妹示例 `faster-whisper` 或 `crisper-whisper`；Fun-ASR 按发话整体返回完成的转写。
