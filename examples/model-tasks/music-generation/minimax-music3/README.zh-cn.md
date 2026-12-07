# 音乐生成 (MiniMax-Music3) 模型任务示例

本示例演示如何通过 model-compose 内置的模型任务功能，在本地运行 MiniMax-Music3 生成音乐。MiniMax-Music3 接受结构化的文本提示词（流派、BPM、调性、情绪、人声、编曲）以及可选的带段落标签的歌词，可生成最长 300 秒的完整人声作品。

## 概述

本示例针对 MiniMax-Music3 组件暴露一个 `generate` 工作流。歌词为可选项——提供歌词可获得演唱人声；若省略该字段，则仅依据提示词生成纯器乐作品。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 支持 CUDA 的 NVIDIA GPU
  - 完全驻留 GPU：约 40 GB VRAM
  - `cpu_offload: model`：约 22 GB VRAM（Hugging Face 自动卸载）
  - `cpu_offload: sequential`：约 8 GB VRAM（对语言模型进行分组卸载，速度最慢）
- Python 3.12 环境（依赖首次运行时自动安装）
- 模型权重约需 25 GB 磁盘空间（首次使用时从 Hugging Face 下载）

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/music-generation/minimax-music3
   ```

2. 无需额外环境配置——模型和依赖会自动管理。

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行 "generate" 工作流（默认）：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "prompt": "Genre: dream pop. BPM: 92. Key: A minor. Mood: wistful, nocturnal. Vocals: female lead, airy. Arrangement: shimmering synth pads, reverb-drenched guitar, soft drum machine.",
         "lyrics": "[verse]\nMidnight neon on the glass\n[chorus]\nHold me til the moment pass",
         "duration": 60
       }
     }'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 填写结构化提示词和（可选）歌词，然后点击 "Run Workflow"

   **使用 CLI：**
   ```bash
   model-compose run --input '{"prompt": "Genre: dream pop. BPM: 92. Key: A minor. ...", "lyrics": "[verse]\n..."}'
   ```

## 组件详情

### MiniMax-Music3 音乐生成组件
- **类型**：带 `music-generation` 任务的模型组件
- **驱动 / 家族**：`custom` / `minimax-music3`
- **模型**：`MiniMaxAI/MiniMax-Music3`
- **流水线**：diffusers `MiniMaxMusic3ModularPipeline`
- **设备**：`cuda`
- **输出格式**：WAV 音频
- **并发**：1（一次仅处理一个请求）

### 模型信息：MiniMax-Music3
- **开发方**：MiniMax AI（许可条款请查看 Hugging Face 模型卡片——通常为研究/非商用，生产环境使用前请务必确认）
- **类型**：带语言模型条件分支的扩散式文本到音乐模型
- **最大时长**：300 秒
- **提示词格式**：支持自由文本，但强烈偏好按 Genre、BPM、Key、Mood、Vocals、Arrangement 列出的结构化布局
- **歌词标签**：`[verse]`、`[chorus]`、`[bridge]` 用于划分人声段落；纯器乐输出请省略歌词

## 工作流详情

### "Generate" 工作流（默认）

**说明**：根据结构化提示词和可选歌词生成歌曲。

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| `prompt` | text | 是 | - | 涵盖流派、BPM、调性、情绪、人声和编曲的结构化描述 |
| `lyrics` | text | 否 | - | 带 `[verse]`、`[chorus]`、`[bridge]` 段落标签的歌词；纯器乐请省略 |
| `duration` | number | 否 | `60.0` | 目标歌曲时长（秒），最大 `300.0` |
| `seed` | integer | 否 | `42` | 用于复现的随机种子 |

#### 输出格式

| 字段 | 类型 | 描述 |
|------|------|------|
| - | audio | 生成的歌曲（WAV） |

## 系统要求

### 最低要求
- **GPU**：支持 CUDA 的 NVIDIA GPU；`cpu_offload: model` 需 24 GB VRAM，`cpu_offload: sequential` 需 8 GB VRAM
- **内存**：建议 32 GB（使用 sequential 卸载时更宽裕为佳）
- **磁盘空间**：模型权重需 25 GB 以上
- **网络**：仅在首次从 Hugging Face 下载时需要

### 性能说明
- 首次运行会从 Hugging Face 下载模型权重（~25 GB）
- Sequential 卸载以速度换取 VRAM——在 8 GB 显卡上生成 60 秒片段通常需数分钟
- 每个组件保持单并发以避免 VRAM 耗尽

## 自定义

### 降低 VRAM 占用
```yaml
component:
  cpu_offload: model        # 约 22 GB，HF 自动卸载
  # cpu_offload: sequential # 约 8 GB，语言模型分组卸载
```

### 生成更长的曲目
```yaml
component:
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics as text}
    params:
      duration: 180   # 最长 300 秒
```

## 故障排除

- **CUDA 显存不足**：先启用 `cpu_offload: model`；若仍然 OOM，再切换到 `cpu_offload: sequential`。同时可降低 `duration`——300 秒片段所需的激活张量远大于 60 秒。
- **人声被忽略或模糊**：确认每段歌词都以独占一行的标签（`[verse]`、`[chorus]`、`[bridge]`）开头。未加标签的文本通常会被丢弃或混入上一段。
- **提示词几乎不起作用**：请遵循结构化布局（`Genre: ... BPM: ... Key: ...`）。缺少这些键的自由描述对模型的引导作用会弱得多。

## 相关示例

- **[yue2](../yue2/)**：使用 YuE2 的本地歌曲生成（符号乐谱 + 声学合成）
- **[music-source-separation](../../music-source-separation/)**：将混合录音拆分为分轨
- **[music-transcription](../../music-transcription/)**：将录音转写为乐谱
