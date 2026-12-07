# Mel-Band RoFormer 音源分离示例

此示例演示在 model-compose 中使用 Mel-Band RoFormer family 提取人声 — 一种在 mel 频带上工作的基于 transformer 的分离器。

## 概述

Mel-Band RoFormer（Lu et al., 2024）是 RoFormer 架构的 mel 变体。它将 STFT 划分为 mel 频带，并让每个频带交替经过 time + frequency transformer 块。与宽带 BS-RoFormer 兄弟相比：

1. **感知加权频谱** — mel 频带更贴近人类听觉
2. **更干净的人声** — MUSDB18-HQ 上单人声提取的当前 SOTA
3. **略重** — 每块计算量高于 BS-RoFormer，但伪影更少，值得这点开销

与本目录中的其他分离器对比：

- `demucs` — 四 stem（vocals/drums/bass/other），hybrid 时域 + 频谱网络，成熟基线
- `mdx23c` / `mdx23c-drumsep` — TFC-TDF v3；擅长多 stem 分割与鼓分件分离
- `mdx-net` — 仅 ONNX，轻且快；两 stem
- `mel-band-roformer`（本示例）— 单人声提取的最高质量

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 `torch`、`torchaudio`、`bs-roformer`、`einops`、`rotary-embedding-torch`、`librosa`、`numpy`、`soxr`、`safetensors` 的 Python 环境（声明为组件 setup requirements，首次运行时自动安装）
- 检查点约 700 MB，首次使用时通过 HuggingFace Hub 下载
- 强烈建议使用 CUDA GPU；CPU 可用但慢 10-20 倍

### 检查点

YAML 指向 KimberleyJensen 社区的 Mel-Band RoFormer 人声检查点：

- 仓库：`KimberleyJensen/Mel-Band-Roformer-Vocal-Model`
- 文件：`MelBandRoformer.ckpt`
- 报告质量：MUSDB18-HQ vocals 上 SDR ≈ 10.5

只要 YAML 的 `params:` 块完全匹配检查点的训练配置，任何 Mel-Band RoFormer `.ckpt` 或 `.safetensors` 都可工作 — 上游仓库通常会在检查点旁发布列出相同值的训练 YAML。

## 如何运行

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/song.mp3" \
     -o vocals.wav
   ```

   **使用 Web UI：**打开 http://localhost:8081，上传音频文件，点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{"audio": "/path/to/your/song.mp3"}'
   ```

## 组件详情

- **驱动**：`custom`，family `mel-band-roformer`
- **模型类**：`bs-roformer` 包中的 `MelBandRoformer`
- **处理**：可配置 chunk 时长与 overlap 的滑窗推理，接缝处 Hann 窗口 cross-fade
- **输出**：44.1 kHz 立体声、16 位 PCM 的 WAV 流（采样率随 mel 滤波器组训练率）

## 架构参数

组件下的 `params:` 块告诉加载器如何构造 `MelBandRoformer(...)` 模块。值必须与检查点完全匹配；不匹配会在启动时以 `state_dict` 形状错误失败。

每个检查点常需调整的字段：

| 字段                     | 典型值         | 说明                                                                |
|--------------------------|----------------|---------------------------------------------------------------------|
| `dim`                    | 192, 256, 384  | Transformer 宽度                                                    |
| `depth`                  | 6, 8, 12       | 堆叠的 time+freq 块数                                                |
| `num_stems`              | 1              | 人声检查点为 1                                                      |
| `num_bands`              | 60             | mel 频带数                                                          |
| `sample_rate`            | 44100          | 必须匹配送入模型的音频                                              |
| `stft_n_fft`             | 2048           | STFT 窗口大小                                                       |
| `stft_hop_length`        | 441, 512       | 44.1 kHz 下目标每秒 100 帧时为 441                                  |
| `flash_attn`             | false / true   | 仅在安装了 `flash-attn` 时设为 true                                 |

## 自定义

### 更快的 Chunk

更大的 chunk 减少拼接开销但提高峰值内存：

```yaml
action:
  audio: ${input.audio as audio}
  params:
    chunk_duration: 12.0   # 每个推理窗口的秒数
    overlap: 0.5           # 相邻 chunk 的 overlap 比例
```

### 多 Stem 检查点

如果检查点产生多个 stem，分别暴露它们：

```yaml
component:
  stems: [ vocals, drums, bass, other ]
  params:
    num_stems: 4
    # ... 其余架构参数 ...
action:
  audio: ${input.audio as audio}
  params:
    stems: [ vocals, drums ]   # 请求子集
```

## 故障排除

1. **首次运行非常慢或看似卡住**：检查点约 700 MB，首次使用时下载。后续运行从 HuggingFace 缓存加载。
2. **启动时 `state_dict` 形状不匹配**：`params:` 块与检查点不匹配。查看检查点随附的训练 YAML 并照抄其架构字段。
3. **`flash_attn` ImportError**：安装 `flash-attn` 或在组件上设 `flash_attn: false`
4. **GPU 内存不足**：降低 `chunk_duration` 与 `overlap`，或设 `component.device: cpu` 作为慢速回退
