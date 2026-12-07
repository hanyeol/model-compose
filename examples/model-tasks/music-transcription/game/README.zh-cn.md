# GAME 人声转写示例

本示例使用 [openvpi GAME](https://github.com/openvpi/GAME) 模型将演唱人声转写为音符事件与 MIDI 文件，通过 model-compose 的 `music-transcription` 任务（`game` 家族）运行。GAME 是一个具备语言感知能力的通用单声部人声转写模型，在英语、日语、中文等多种语言上都能稳定工作。

## 概述

- **家族**: `game`（custom 驱动，ONNX Runtime 后端）
- **上游**: openvpi/GAME v1.0.3 发布的权重包
- **权重包**: `small`、`medium` (默认)、`large`
- **输入**: 人声录音（ffmpeg 可读的任意格式），内部重采样到模型原生采样率
- **输出**: MIDI 文件 + 音符事件 + 时长元数据
- **许可证**: MIT

## 模型准备（自动）

将 `model:` 设置为 `small`、`medium` 或 `large`。首次运行时驱动会从 openvpi GitHub release 下载对应的 `GAME-1.0.3-<size>-onnx.zip`，解压出 5 个 ONNX 模块与 `config.json`，并缓存到 model-compose 的模型缓存目录。无需手动下载。

## 准备

- 已安装 model-compose 并加入 PATH
- `onnxruntime`（可用时自动带 GPU/CUDA/CoreML extras）在首次运行时自动安装
- `numpy`、`soxr`、`pretty_midi` 也会在首次运行时自动安装
- 长录音用 GPU 更合适，短片段 CPU 也能应付

## 运行方式

启动控制器：

```bash
model-compose up
```

转写演唱片段：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/vocal.wav" \
  -F 'input={"audio": "@audio", "language": "en"}' \
  --output response.json
```

或打开 http://localhost:8081 的 Gradio 界面，上传音频并检查返回的 MIDI / notes / duration。

## 工作流

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `audio` | audio (文件) | 是 | - | 待转写的人声录音 |
| `language` | text | 否 | - | 目标语言代码 (如 `en`、`ja`、`zh`)；留空则使用模型通用设置 |
| `return_midi` | boolean | 否 | `true` | 响应中包含渲染后的 MIDI |
| `return_notes` | boolean | 否 | `true` | 包含每个音符事件 |
| `return_metadata` | boolean | 否 | `true` | 包含时长元数据 |

输出字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `midi` | file (audio/midi) | 转写后的 MIDI（固定 120 BPM 以便秒↔tick 往返一致） |
| `notes` | json | `{start_time, end_time, pitch, velocity}` 列表 |
| `duration` | number | 输入音频时长（秒） |

## 提示

- GAME 是**单声部**模型。请输入纯人声轨道。若歌曲含有伴奏，应先做音源分离（参见 `music-source-separation` 示例）提取人声 stem 再转写。
- GAME 不预测 velocity；驱动会填入常数占位，避免下游 MIDI 写入端把 velocity 当作 0。
- 权重包大小在速度与转写质量之间权衡：`small` 最快，`large` 最准确。建议先试 `medium`。
- 每个权重包支持的 `language` 列表位于其 `config.json` 中；传入不支持的代码会抛出错误并列出可用代码。
- `d3pm_steps` 仅对以 `loop=true` 导出的权重包生效，其他权重包会忽略该值。
