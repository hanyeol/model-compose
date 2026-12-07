# Marian 翻译示例

本示例使用 Helsinki-NLP MarianMT 检查点 `Helsinki-NLP/opus-mt-en-fr` 将英文文本翻译为法文，通过 model-compose 的 `text-to-text` 任务运行。Marian 检查点是严格的单向翻译器，每个语言对对应一个检查点，但每个检查点只有约 300 MB，CPU 上也足够快，非常适合离线翻译管道。

## 概述

- **架构**: `marian` (Marian seq2seq transformer)
- **模型**: [`Helsinki-NLP/opus-mt-en-fr`](https://huggingface.co/Helsinki-NLP/opus-mt-en-fr)
- **方向**: 英文 -> 法文 (由检查点固定)
- **许可证**: Apache-2.0 (基于 OPUS 数据训练)
- **优点**: 小、快、CPU 友好；`Helsinki-NLP/opus-mt-*` 命名空间下提供数百种语言对

## 准备

- 已安装 model-compose 并加入 PATH
- 约 400 MB 磁盘用于检查点，2 GB 以上内存
- 首次运行会从 HuggingFace Hub 下载模型

## 运行方式

启动控制器：

```bash
model-compose up
```

调用工作流：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today."}}'
```

或打开 http://localhost:8081 的 Gradio 界面提交英文文本。

## 工作流

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `text` | text | 是 | 需要翻译的英文句子或段落 |

输出：

| 字段 | 类型 | 说明 |
|------|------|------|
| `translated` | text | 翻译得到的法文 |

## 提示

- Marian 是语言对专用模型；若要切换翻译方向，请将 `model:` 换成 `Helsinki-NLP/opus-mt-<src>-<tgt>` 下的其他仓库（例如 `opus-mt-en-de`、`opus-mt-ko-en`、`opus-mt-fr-en`）。`architecture: marian` 保持不变。
- Marian 可以较好地处理约 512 token 以内的段落；更长的文档建议先按句切分再分别调用并拼接结果。
- 束搜索 (`num_beams: 4`) 比贪婪解码更流畅，但会增加一点延迟；对吞吐量敏感时可改为 `num_beams: 1`。
- 若希望用单个检查点覆盖 50 种语言、任意方向翻译，可参考姐妹示例 mBART。
