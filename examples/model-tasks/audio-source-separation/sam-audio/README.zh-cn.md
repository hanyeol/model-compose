# Audio Source Separation 模型任务示例 (SAM-Audio)

本示例演示如何通过 model-compose 的 `audio-source-separation` 任务与 Meta 的 **SAM-Audio** 模型，以目标声音的自然语言描述为引导，从复杂的音频混合中分离出任意声音。

## 概述

本工作流返回仅包含你用提示词描述的声音的 WAV 文件——其他内容一律丢弃：

1. **语言查询分离**：用普通文本描述目标声音（例如 `thunder`、`man speaking`、`car honking`）
2. **基于基础模型的分离**：首次运行时从 HuggingFace 拉取 SAM-Audio-Small（small 变体在 `float16` 下可装入单张 24GB 显卡）
3. **可选时间锚定**：当声音仅出现在片段的部分时间内时，使用 `{start, end}` 区间缩小目标范围
4. **可选重排序**：生成多个候选并按 CLAP/Judge 分数挑选最优——以延迟换取更高质量

## 准备

### 前置条件

- 已安装 model-compose 并加入 PATH
- **配备 CUDA GPU 的 Linux x86_64 主机**，至少 24GB 显存（参见下文平台/硬件说明）
- 已获批访问 `facebook/sam-audio-*` 系列的 HuggingFace 账号（检查点为受限访问）；示例默认使用 `sam-audio-small`
- 进程可用的 HuggingFace token（`hf auth login` 或 `HF_TOKEN` 环境变量）

> SAM-Audio 依赖多个仅能通过 Git 获取的依赖（`dacvae`、`imagebind`、`perception-models`、一个 CLAP 分支）。本示例使用 model-compose 的 `virtualenv` 运行时，使这些安装与全局 Python 隔离；因为 SAM-Audio 锁定 `huggingface_hub<2`、`transformers<5` 与 `torch<=2.11`，这会与大多数主机已经安装的当前发行版冲突，所以必须隔离。

> **平台说明**：SAM-Audio 会（通过 `perception-models`）引入 `decord`，而该包仅提供 `manylinux2010_x86_64` 和 `win_amd64` 的 wheel。在 Apple Silicon（`macosx_*_arm64`）上安装会失败。`decord` 的 Windows wheel 虽然存在，但本示例依赖的更广 CUDA 工具链假定 Linux。请使用配备 NVIDIA GPU 的 Linux x86_64 主机。

> **硬件说明**：SAM-Audio 加载一个 DiT 分离器，以及 PE-AV、ImageBind、CLAP、RoBERTa 和 DAC-VAE 等姊妹编码器。即使是 `sam-audio-small` 也需要在 CUDA 运行时之外额外约 **22GB 显存**，所以示例固定 `precision: float16` 并设置 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` 以塞入单张 24GB 显卡。`sam-audio-large` 在 24GB 上无法装入；仅在 ≥ 48GB 显存的 GPU 上使用。

### 为什么使用语言查询分离

传统的音乐源分离将混合拆成固定 stem（人声/鼓/贝斯/其他）。音频源分离将其泛化到 **任何** 你能描述的声音：

- **声音设计清理**：从外场录音或电影混音中提取特定效果（雨声、掌声、旋翼噪声）
- **数据集整理**：为下游模型训练分离出某一目标声类
- **可及性/翻译**：在 ASR 之前削弱语音内容中的背景音乐或音效
- **创意再混**：只保留你想要的声音，丢弃其余

注意：SAM-Audio 返回的是 *已分离的音频*，而不是时间标签。如果只需要事件边界，请改用面向检测的任务。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 基本的语言查询分离。由于工作流以流式方式返回 WAV，因此
   # 需要 `output_only=true`。
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/clip.mp3" \
     -F "input={\"audio\": \"@audio\", \"prompt\": \"thunder\"}" \
     -F "output_only=true" \
     -o target.wav

   # 更高质量的分离（区间预测 + 候选重排序）
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/clip.mp3" \
     -F "input={\"audio\": \"@audio\", \"prompt\": \"car honking\", \"predict_spans\": true, \"reranking_candidates\": 8}" \
     -F "output_only=true" \
     -o target.wav
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传音频文件（MP3、WAV、FLAC 等）
   - 输入描述目标声音的简短名词短语或动词短语（小写，例如 `thunder`，而不是 `Thunder can be heard in the background`）
   - 根据需要启用 `predict_spans` 并提高 `reranking_candidates`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   # 基本语言查询分离
   model-compose run audio-source-separation-with-sam-audio --input '{
     "audio": "/path/to/your/clip.mp3",
     "prompt": "thunder"
   }'

   # 开启区间预测与重排序
   model-compose run audio-source-separation-with-sam-audio --input '{
     "audio": "/path/to/your/clip.mp3",
     "prompt": "car honking",
     "predict_spans": true,
     "reranking_candidates": 8
   }'
   ```

## 组件详情

### Audio Source Separation 模型组件（默认）

`separator` 组件在本地加载 SAM-Audio-Small 并暴露分离动作。关键 YAML 键：

- `prompt` — 目标声音的自然语言描述。小写名词/动词短语形式更贴近训练分布；使用 `thunder` 而不是完整句子。
- `params.predict_spans` — 为 `true` 时，SAM-Audio 会自动检测目标声音出现的时间段。对非环境音事件（掌声、鸣笛）尤其有用。会带来额外延迟和显存消耗。
- `params.reranking_candidates` — 生成 N 个候选分离并由内部评分器挑选最优。`1` 最快；`4-8` 对困难输入可明显提升清晰度。
- `params.sample_rate` — 覆盖返回音频的采样率。默认为模型原生采样率（48kHz）。

组件也接受（本示例中未展示）：

- `spans` — 目标声音出现的明确时间区间。每项为秒为单位的 `{start, end}`，可选 `polarity: positive | negative`——positive 区间标记目标存在的位置；negative 区间在该处主动抑制模型。未指定的区域保持中性。
- `visual` — 用于视觉提示的 `{video, mask}` 对：一个视频片段加上帧数相同的二值掩码，用于分离画面中某个视觉目标的声音。该模式使用 `*-tv` 变体（`facebook/sam-audio-large-tv`）。

### 可选模型

提供三个尺寸层级和视觉微调变体：

| 模型 | 变体 | 适用场景 |
|---|---|---|
| `facebook/sam-audio-small` | base | 最快；显存更低——本示例使用 |
| `facebook/sam-audio-base` | base | 平衡 |
| `facebook/sam-audio-large` | base | 通用质量最佳；需要 ≥ 48GB 显存 |
| `facebook/sam-audio-*-tv` | tv | 更好的目标正确性与视觉提示 |

修改 YAML 中的 `model` 键即可切换。四种变体都位于同一 HuggingFace 系列下，只需一次访问申请即可覆盖全部。

## 故障排查

- **首次运行提示 "The model repo is gated"**：到该模型的 HuggingFace 页面申请访问，并确认 token 已加载（`hf auth login` 或 `HF_TOKEN`）。
- **CUDA out of memory**：保留示例 YAML 中的 `precision: float16` 和 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`，把 `reranking_candidates` 降到 `1`，并关闭 `predict_spans`。在 24GB 卡上 SAM-Audio-Small 大约只剩 1GB 的余量，这是可运行的最小值。若仍然 OOM，请释放该 GPU 上其他进程或换更大的卡。
- **提示返回静音/噪声**：改成简短的小写名词短语（用 "thunder" 而不是 "a thunderclap"）。对短促、非环境音的声音，启用 `predict_spans=true` 通常有帮助。
- **"Streaming output requires output_only=true"**：工作流以流的方式返回 WAV 主体；请在 API 请求中传 `output_only=true`（示例中已给出），或使用 CLI/WebUI（它们会自动处理）。
- **MPS / CPU 运行失败或卡住**：SAM-Audio 实际上只在 CUDA 上可用，其视觉编码器和 DAC-VAE 编解码器假定真实 GPU。
- **首次 `up` 耗时 10 分钟以上**：model-compose 会创建专用 virtualenv 并下载 SAM-Audio 及其姊妹编码器（ImageBind 4.5GB、PE-AV、CLAP、DAC-VAE、RoBERTa）。后续运行会复用 venv 和 HuggingFace 缓存。
