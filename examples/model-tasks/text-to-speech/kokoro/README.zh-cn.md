# 文字转语音示例 (Kokoro 82M)

本示例使用 hexgrad 的 Kokoro 82M 在本地合成语音。这是一款可在 CPU 上以近乎实时的速度运行的开放权重 TTS 模型,侧重自然韵律而非极端表现力。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 Kokoro 82M 的足够资源 (建议 4GB 以上 RAM)
- 首次下载模型 (~330MB,另加语音包) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 默认的美式英语女声
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Hello from Kokoro, a compact on-device voice."}}' \
     -o output.wav

   # 指定其他音色与速度
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "This line is read a bit faster, by a British male voice.", "voice": "bm_george", "speed": 1.15}}' \
     -o output.wav
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入要合成的 `text`
   - 可选切换 `voice` (例如 `af_heart`、`am_michael`、`bf_emma`、`bm_george`) 或 `speed`
   - 点击 "Run Workflow" 获取 `.wav` 文件

## 组件说明

- **模型**: [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)
- **系列**: `kokoro` (custom 驱动)
- **参数量**: 8,200 万 — 可在 CPU 上实时运行
- **采样率**: 24 kHz
- **语言**: 英语 (美式 + 英式);社区语音包可扩展更多语言
- **许可证**: Apache-2.0

### 输入参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `text` | text | — | 要合成的文本 |
| `voice` | text | `af_heart` | Kokoro 音色 ID (例如 `af_bella`、`am_michael`、`bf_isabella`、`bm_george`) |
| `speed` | number | 1.0 | 语速倍率,1.0 为自然速度,数值越大朗读越快 |

### 音色 ID 命名规则

音色 ID 遵循 `<口音><性别>_<名字>` 格式:

- 口音: `a` (美式英语), `b` (英式英语)
- 性别: `f` (女声), `m` (男声)
- 名字: 简短别名 (如 `heart`、`bella`、`michael`、`george`)

完整列表 (包含非英语音色) 请参见 Kokoro 模型卡。

## 提示

- **短句效果最佳**: Kokoro 对对话长度的片段支持最好。对于段落,请按句子切分后再逐句调用并拼接结果。
- **发音提示**: Kokoro 会自然处理标点,利用逗号/句号可以塑造韵律;不支持显式 IPA。
- **GPU 可选**: 对批量请求可切换到 `device: cuda` 降低延迟,单条语音在 CPU 上已能实时合成。

## 故障排查

- **缺少音色**: 若 `voice` ID 未知,驱动会提示可用音色列表。请确认当前 Kokoro 版本中是否包含该音色。
- **首次请求较慢**: 首次下载权重 (~330MB) 并加载语音包需要约一分钟,之后的请求会复用缓存。
- **长文本韵律生硬**: 将文本按句长切分,每段单独调用工作流。
