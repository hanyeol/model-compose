# 语音转文字 TinyASR 模型任务示例

本示例演示如何使用 **TinyASR** 将音频转录为纯文本。TinyASR 是 Telegram 于 2026 年 12 月发布的紧凑型 INT4 量化语音识别器，每个语言包仅 30–40 MB，完全在 CPU 上运行，因此适用于小型实例、边缘设备以及没有 GPU 的环境。

## 概述

此工作流提供本地语音转文字转录功能：

1. **超小占用**：每个语言包在磁盘上仅 30–40 MB，加载时大约需要 50 MB 内存
2. **仅 CPU**：无需 GPU、CUDA 或 torch — 可在任何 x86-64 或 Apple Silicon 机器上运行
3. **语言包**：每种语言或语言组合对应一个包（例如韩语为 `ko`，英语/俄语/乌克兰语为 `en-ru-uk`）；首次使用时下载并在本地缓存
4. **单词级时间戳**：启用 `return_timestamps` 后可获取每个单词的起止时间
5. **离线模式**：可使用本地 `.tzf.gz` 包文件搭配 `offline: true`，避免任何网络访问
6. **高速**：在现代 CPU 上大约以 40–120 倍实时速度运行；适合大规模批量转录或并行流

## 准备工作

### 先决条件

- 已安装 model-compose 并在 PATH 中可用
- Python 3.12 或更高版本（`tinyasr` 包的最低要求）
- 缓存语言包所需的充足磁盘空间（每个 30–40 MB）

### 为什么选择 TinyASR

与 Whisper 级模型相比，TinyASR 位于"够用且非常小"的一端：

**优势：**
- **体积**：每个语言包比 Whisper-small 小一个数量级
- **速度**：无需 GPU；在同一 CPU 上通常远快于 Whisper-large
- **隐私**：所有音频处理都在本地进行；数据不会离开机器
- **低设置成本**：无需 torch、CUDA 工具包或 Xet — 只需 `tinyasr` wheel

**权衡：**
- **精度上限**：在干净旁白基准上不及 Whisper-large；电话与嘈杂音频上的质量上游未单独衡量 — 请用你自己的样本进行验证
- **许可证**：`tinyasr` Python wheel 采用 GPL-3.0-or-later 许可，model-compose 默认不会安装；如需使用请显式安装 (`pip install tinyasr`)
- **不支持区间限制**：不支持 `span`（时间范围裁剪）；如需部分解码请在外部裁剪音频
- **没有实时 token 流**：`streaming: true` 会在整个片段结束后重新发出已解码的片段，而不是增量产生 token

### 环境配置

1. 导航到此示例目录：
   ```bash
   cd examples/model-tasks/speech-to-text/tiny-asr
   ```

2. 安装可选的 TinyASR 依赖（GPL-3.0-or-later）：
   ```bash
   pip install tinyasr
   ```

3. 无需额外的环境配置 — 语言包会在首次运行时下载并缓存到本地。

## 如何运行

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/call.wav" \
     -F 'input={"audio": "@audio", "language": "ko"}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传音频文件（MP3、WAV、FLAC、M4A 等）
   - 可选择设置 `language` — 使用默认韩语包时保持为 `ko`
   - 点击"Run Workflow"按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"audio": "/path/to/call.wav", "language": "ko"}' \
     | jq -r '.transcription' > transcript.txt
   ```

## 组件详情

### 语音转文字模型组件（默认）
- **类型**：带 speech-to-text 任务的模型组件
- **用途**：使用单个 TinyASR 语言包进行仅 CPU 的本地转录
- **包**：`ko`（韩语）
- **Family**：tiny-asr
- **功能**：
  - 首次使用时自动下载并缓存语言包
  - 支持多线程解码的 INT4 权重
  - 可选的本地 `.tzf.gz` 文件离线模式

### 模型信息：TinyASR
- **开发者**：Telegram Messenger（引擎作者：dkaraush；2026 年 12 月发布）
- **架构**：自研小型 ASR 引擎，INT4 量化
- **可用语言包**：约 35 个包涵盖 75+ 种语言（例如 `ko`、`ja`、`zh`、`en-ru-uk`、`fr-de`、`es-it-pt`）
- **能力**：多语言转录，可选单词级时间戳，在包内支持自动语言检测

## 工作流详情

### "Speech to Text (TinyASR)" 工作流（默认）

**描述**：使用仅 CPU 的 TinyASR 语言包将音频转录为文本。

#### 作业流程

此示例使用简化的单组件配置，没有显式作业。

```mermaid
graph TD
    J1((Default<br/>job))
    C1[TinyASR<br/>component]

    J1 -.-> C1
    C1 -.-> |transcript| J1

    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### 输入参数

| 参数 | 类型 | 必需 | 默认值 | 描述 |
|-----|------|------|--------|------|
| `audio` | audio | 是 | - | 输入音频文件（MP3、WAV、FLAC、M4A 等） |
| `language` | text | 否 | `ko` | 已加载语言包可识别的语言代码；留空则由包自动检测 |

#### 输出格式

| 字段 | 类型 | 描述 |
|-----|------|------|
| `transcription` | text | 以单个纯文本字符串形式返回的完整转录结果 |

## 系统要求

### 最低要求
- **RAM**：1GB（语言包本身大约占用 50MB）
- **磁盘空间**：每个语言包 50MB
- **CPU**：任何 x86-64（glibc 2.28+）或 Apple Silicon 机器；多核有助于吞吐量
- **互联网**：仅首次下载语言包时需要

### 性能说明
- 首次运行会下载所选语言包（30–40 MB）
- 语言包缓存后，模型加载通常可在一秒内完成
- CPU 线程数可通过组件的 `threads` 字段调整

## 自定义

### 选择其他语言包

将 `pack` 字段替换为 TinyASR 发布的任何代码。多语言包在相关语言之间共享权重：

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: en-ru-uk       # 英语、俄语、乌克兰语共用一个包
```

常用选项：`ko`、`ja`、`zh`、`fr-de`、`es-it-pt`、`ar`、`hi-mr-ur`、`en-ru-uk`、`nl-sv-no-da-is-af`。

### 返回单词级时间戳

启用 `return_timestamps` 并设置 `timestamp_level: word` 即可获取每个单词的起止时间：

```yaml
workflow:
  job:
    input: ${input}
    output:
      transcription: ${output as json}

component:
  action:
    audio: ${input.audio as audio}
    language: ${input.language | ko}
    return_timestamps: true
    timestamp_level: word
```

### 使用本地语言包的离线运行

将 `pack` 指向磁盘上的 `.tzf.gz` 文件并设置 `offline: true`，即可在加载时完全避免网络访问：

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: /opt/tinyasr-packs/ko.tzf.gz
  offline: true
```

### 调整 CPU 线程数

在多核机器上可提高线程数以获得更高吞吐量。单个解码器并非高度可并行化，超过 4 个线程后收益递减：

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: ko
  threads: 4
```

## 故障排除

### 常见问题

1. **"No module named 'tinyasr'"**：使用 `pip install tinyasr` 显式安装 wheel — 默认不会自动安装
2. **语言包下载失败**：检查互联网连接；对于隔离网络环境，自行获取 `.tzf.gz` 文件并搭配 `offline: true` 使用本地路径
3. **极短片段上的空转录**：TinyASR 的内部 VAD 可能会丢弃低于一秒的输入；请在上游对音频进行填充或禁用 VAD
4. **电话音频上的精度下降**：TinyASR 期望 16 kHz 单声道；请确保从 8 kHz 上采样时不会引入伪影，并考虑在转录前进行降噪处理

### 性能优化

- **语言**：显式设置 `language` 可跳过多语言包内的语言检测，速度略有提升
- **线程**：将 `threads` 提高到可用核心数；4 线程左右开始出现收益递减
- **批处理**：对于大量语料，宜并行运行多个工作流调用，而不是增加单个解码器的线程数

## 相关示例

- [speech-to-text](../speech-to-text) — 基于 HuggingFace transformers 的标准 Whisper
- [speech-to-text-faster-whisper](../speech-to-text-faster-whisper) — 基于 CTranslate2 的更快长音频转录
- [speech-to-text-crisper-whisper](../speech-to-text-crisper-whisper) — 带单词级时间戳的逐字转录
- [speech-to-text-vibevoice](../speech-to-text-vibevoice) — 带说话人归属的长音频转录
