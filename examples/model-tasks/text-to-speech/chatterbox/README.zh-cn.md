# 文字转语音示例 (Chatterbox)

本示例使用 Resemble AI 的开放权重 Chatterbox TTS 模型在本地合成英语语音。Chatterbox 可在 CPU 或 GPU 上运行，内置英文说话人，并支持从一小段参考音频进行零样本音色克隆——这里用两个共享同一模型实例的工作流将这两种能力对外暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 Chatterbox 的足够资源 (建议 8GB+ 内存；强烈建议 GPU)
- 首次下载模型需要网络连接 (`chatterbox-tts` 包会在首次使用时获取权重)

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行默认工作流——默认说话人:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Hello from Chatterbox, an open-weight on-device voice."}}' \
     -o output.wav

   # 调整情感范围与 CFG
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Oh wow, that was incredible!", "exaggeration": 0.8, "cfg_weight": 0.3}}' \
     -o output.wav
   ```

3. 运行克隆工作流——用参考音频的音色朗读 `text`:

   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "workflow_id=clone" \
     -F "ref=@/path/to/speaker.wav" \
     -F 'input={"text": "This is my cloned voice reading a new line.", "reference_audio": "@ref"}' \
     -o output.wav
   ```

   **使用 Web UI:**
   - 打开 http://localhost:8081
   - 选择任一工作流
   - 对 `clone`，上传 5 秒以上的 `reference_audio` 片段
   - 点击 "Run Workflow" 获得 `.wav` 文件

## 组件说明

- **模型**: [ResembleAI/chatterbox](https://huggingface.co/ResembleAI/chatterbox)
- **系列**: `chatterbox` (custom 驱动)
- **权重**: `chatterbox-tts` 包在首次使用时自动下载；YAML 中的 `model:` 字段仅作文档指引。
- **骨干**: 0.5B Llama 基座 TTS，带 Perth 水印器
- **语言**: 英语
- **采样率**: 24 kHz
- **许可证**: MIT

### 动作

该组件暴露两个共享同一模型实例的动作:

- `generate-voice` (method: `generate`) — 使用 Chatterbox 内置英文说话人朗读 `text`
- `clone-voice` (method: `clone`) — 以参考片段的音色朗读 `text` (零样本)

### 输入参数

#### `generate` 工作流

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `text` | text | — | 要合成的文本 |
| `exaggeration` | number | 0.5 | 情感夸张度；0.0 单调，1.0 戏剧化 |
| `cfg_weight` | number | 0.5 | Classifier-free guidance 权重；越低越中性，越高越贴近提示 |
| `temperature` | number | 0.8 | 控制语音变化的采样温度 |

#### `clone` 工作流

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `text` | text | — | 要以克隆音色合成的文本 |
| `reference_audio` | audio | — | 待克隆的参考片段。建议 5 秒以上的干净单人语音 |
| `exaggeration` | number | 0.5 | 同上 |
| `cfg_weight` | number | 0.5 | 同上 |
| `temperature` | number | 0.8 | 同上 |

## 提示

- **参考音频长度重要**: 5–15 秒的干净单人语音效果最佳。噪音或多说话人会导致漂移。
- **搭配 `exaggeration` 与 `cfg_weight`**: 高表现力克隆 (`exaggeration` 0.7–1.0) 时，把 `cfg_weight` 降到 0.3 以抵消夸张带来的加速倾向。
- **强烈建议 GPU**: 设置 `device: cuda` 可接近实时合成。CPU 也能工作，但在相同硬件上比 Kokoro 慢数倍——Chatterbox 是 0.5B 模型而非 82M。
- **先用短句验证**: 合成段落前，先用一句话确认 `exaggeration` / `cfg_weight` 配置。

## 故障排查

- **首次请求较慢**: 首次 `from_pretrained` 会下载 Chatterbox 权重 (~1 GB) 并预热 Llama 骨干。后续请求复用已加载模型。
- **克隆声音通用无特点**: 参考片段过短、含噪或多说话人。使用 5 秒以上干净的单声道 WAV。
- **表情丰富句子语速过快**: 保持 `exaggeration` 不变的同时，把 `cfg_weight` 降到 0.3 左右。
- **CUDA 显存不足**: fp16 下 Chatterbox 约需 1 GB，加上长输入的激活显存。降低 `max_concurrent_count` 并按句切分长输入。

## 相关示例

- `text-to-speech/kokoro`: 适合 CPU 快速合成的 82M 端侧模型，带精选音色
- `text-to-speech/fireredtts3-clone`: 支持多语种的更大零样本克隆模型
- `text-to-speech/cosyvoice-clone`: 另一款零样本克隆骨干
