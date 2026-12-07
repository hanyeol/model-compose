# 语音转文字示例 (Voxtral Small 24B)

本示例使用 Mistral AI 的 Voxtral Small 24B — 一款多语言语音+语言模型 — 进行音频转写,由 model-compose 内置的 speech-to-text 任务以 `voxtral` 架构暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- bfloat16 下建议使用至少 48GB 显存的 GPU 运行 Voxtral Small 24B;较小显卡可启用 CPU 卸载或量化
- 具备 `mistralai/Voxtral-Small-24B-2507` 访问权限的 HuggingFace 访问令牌
- 首次下载模型 (~48GB) 需要网络连接

### 受限模型: HuggingFace 访问令牌

**Voxtral Small 24B 为受限模型。** 运行本示例前请完成:

1. 访问 https://huggingface.co/mistralai/Voxtral-Small-24B-2507 并同意 Mistral 的许可条款。
2. 在 https://huggingface.co/settings/tokens 创建具备受限模型读取权限的 HuggingFace 访问令牌。
3. 在运行 `model-compose` 的 shell 中导出它:
   ```bash
   export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

若未设置有效的 `HF_TOKEN`,首次下载权重会因 HuggingFace Hub 返回 401/403 而失败。

## 运行方式

1. 启动服务:
   ```bash
   HF_TOKEN=hf_xxx model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 以源语言转写 (自动识别语言)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[audio]=@/path/to/audio.wav"

   # 将非英语音频翻译为英文
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[audio]=@/path/to/korean.wav" \
     -F "input[task]=translate"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传音频文件 (WAV、MP3、FLAC 等)
   - 可选设置 `language` (ISO 639-1 代码) 或将 `task` 切换为 `translate`
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [mistralai/Voxtral-Small-24B-2507](https://huggingface.co/mistralai/Voxtral-Small-24B-2507)
- **架构**: `voxtral` (24B 多模态语音-语言模型)
- **语言**: 多语言 — 对英语、法语、西班牙语、德语、意大利语、葡萄牙语、印地语、阿拉伯语、中文支持良好
- **模式**: `transcribe` (保留源语言) 与 `translate` (输出英文)
- **许可证**: Mistral Community License (商业条款请以模型卡为准)

### 输入参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `audio` | audio | — | 要转写的音频文件 (WAV、MP3、FLAC 等) |
| `language` | text | (自动) | 源语言的 ISO 639-1 代码,留空自动识别 |
| `task` | select | `transcribe` | `transcribe` 保留源语言;`translate` 输出英文 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `transcription` | json | 带有分段时间戳的转写文本 |

## 提示

- **长音频**: Voxtral 原生支持长音频,超过 30 秒的文件会自动分段。
- **代码切换**: 多语种混合音频无需设置 `language` 也能良好转写,自动识别会挑选主导段落的语言。
- **更小的变体**: 面向 16GB 显存可将模型改为 `mistralai/Voxtral-Mini-3B-2507` (同样受限)。

## 故障排查

- **下载模型时返回 HTTP 401/403**: `HF_TOKEN` 缺失或无效,或未在 HuggingFace 上同意许可。
- **内存不足**: 在组件中添加 `cpu_offload: model`,启用 4-bit 量化,或切换到 3B Voxtral-Mini 变体。
- **首次请求较慢**: 首次下载权重 (~48GB) 并构建 pipeline 需要几分钟,之后的请求会复用缓存。
