# mBART-50 多对多翻译示例

本示例使用单一检查点 `facebook/mbart-large-50-many-to-many-mmt` 在 50 种支持语言之间任意方向翻译，通过 model-compose 的 `text-to-text` 任务运行。与 Marian（每个语言对一个检查点）不同，mBART-50 在推理时通过强制生成第一个 token 来指定目标语言。

## 概述

- **架构**: `mbart` (multilingual seq2seq transformer)
- **模型**: [`facebook/mbart-large-50-many-to-many-mmt`](https://huggingface.co/facebook/mbart-large-50-many-to-many-mmt) (约 6.1 亿参数)
- **语言**: 50 种，任意方向 (`en_XX`, `ko_KR`, `fr_XX`, `zh_CN`, `ja_XX`, `de_DE`, `es_XX`, `ru_RU`, `ar_AR`, ...)
- **许可证**: MIT
- **优点**: 一个模型即可覆盖多种翻译方向，特别适合每个请求目标语言不同的场景

## 准备

- 已安装 model-compose 并加入 PATH
- 约 2.5 GB 磁盘用于检查点，建议 8 GB 以上内存（为吞吐量强烈建议配 GPU）
- 首次运行会从 HuggingFace Hub 下载模型

## 运行方式

启动控制器：

```bash
model-compose up
```

调用工作流（英文 -> 法文，再英文 -> 韩文）：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today.", "target_lang": "fr_XX"}}'

curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today.", "target_lang": "ko_KR"}}'
```

或打开 http://localhost:8081 的 Gradio 界面，输入文本并选择目标语言代码。

## 工作流

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `text` | text | 是 | - | 需要翻译的文本 |
| `target_lang` | text | 否 | `fr_XX` | 目标语言的 mBART-50 代码（如 `ko_KR`、`zh_CN`、`ja_XX`） |

输出：

| 字段 | 类型 | 说明 |
|------|------|------|
| `translated` | text | 翻译为所选目标语言的文本 |

## 提示

- mBART-50 使用 `<lang>_<REGION>` 代码而不是 ISO-639-1：如 `en_XX`、`fr_XX`、`de_DE`、`ko_KR`、`zh_CN`、`ja_XX` 等。完整 50 种语言列表见模型卡片。
- 本配置下由 tokenizer 自动检测源语言，对大多数输入都能很好地工作；若需严格控制，可在自定义脚本中显式设置 tokenizer 的 `src_lang`。
- 高资源语言对的翻译质量很好，低资源语言则明显较弱，必要时可与 Marian 的专用语言对模型对比。
- 当延迟比流畅度更重要时，可将 `num_beams` 降至 `1` 以加快推理。
