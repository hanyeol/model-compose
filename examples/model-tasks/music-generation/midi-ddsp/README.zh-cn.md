# MIDI-DDSP 合成示例

本示例使用 Google Magenta 的 MIDI-DDSP 将单声部 MIDI 文件渲染为富有表情的器乐音频，通过 model-compose 的 `music-generation` 任务（`midi-ddsp` 家族）运行。MIDI-DDSP 分为两级：先由 expression generator 产生每个音符的演奏控制信号（颤音、亮度、起音噪声、音量等），再由 DDSP 合成器针对所选的管弦乐器渲染波形。

## 概述

- **家族**: `midi-ddsp` (custom 驱动)
- **上游**: [magenta/midi-ddsp](https://github.com/magenta/midi-ddsp)
- **乐器**: URMP 训练的 13 种音色 — violin, viola, cello, double-bass, flute, oboe, clarinet, saxophone, bassoon, trumpet, horn, trombone, tuba
- **输出**: 16 kHz 单声道 WAV
- **输入限制**: 仅支持**单声部** MIDI；多声部会报错
- **许可证**: Apache-2.0

## 模型准备（手动）

与本仓库的大多数示例不同，MIDI-DDSP 无法自动下载权重 —— 上游检查点内置于 `midi-ddsp` Python 包中，而不在 HuggingFace Hub 上，需要先在本地导出：

```bash
pip install midi-ddsp
midi_ddsp_download_model_weights
```

下载器会打印输出目录。将该目录复制或软链接到 `model-compose.yml` 旁的 `./models`，使布局如下：

```
models/
├── synthesis_generator/
│   ├── 50000.index
│   └── 50000.data-00000-of-00001
├── expression_generator/
│   ├── 5000.index
│   └── 5000.data-00000-of-00001
└── train.log
```

## 准备

- 已安装 model-compose 并加入 PATH
- Python 环境兼容 `tensorflow>=2.7,<=2.11`（上游上限为 TF 2.11，更高版本不支持）
- `midi-ddsp`、`pretty_midi`、`protobuf<=3.20` 会在首次运行时自动拉取
- 约 500 MB 磁盘用于检查点目录；短片段用 CPU 即可

## 运行方式

启动控制器：

```bash
model-compose up
```

使用默认小提琴音色渲染 MIDI 文件：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "midi=@/path/to/melody.mid" \
  -F 'input={"midi": "@midi", "instrument": "violin"}' \
  --output rendered.wav
```

或打开 http://localhost:8081 的 Gradio 界面，上传 MIDI 文件、选择乐器并下载音频。

## 工作流

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `midi` | file (.mid) | 是 | - | 单声部 MIDI 输入 |
| `instrument` | text | 否 | `violin` | 13 种 URMP 音色之一 |
| `pitch_offset` | number | 否 | `0` | 合成前施加的半音移调 |
| `speed_rate` | number | 否 | `1.0` | 施加在音符时序上的播放速率倍乘 |

输出: audio/wav（16 kHz 单声道）。

## 提示

- MIDI-DDSP 不能合成和弦。如果单条轨道中存在重叠音符，请先拆分为各自的单声部轨道再调用。
- API 中乐器名使用连字符（`double-bass`），驱动会转为模型期望的两词形式。
- 表现控制项（vibrato_extent、brightness、attack_noise、volume、volume_fluctuation）可按请求固定。取消 `model-compose.yml` 中对应键的注释即可用全局常数覆盖 expression generator 的逐音符数值。
- TensorFlow 上限 `<=2.11` 很严格，上游训练 API 在更新的 TF 版本上会失效。请让驱动管理自己的环境，不要与其他 TF 项目混用。
