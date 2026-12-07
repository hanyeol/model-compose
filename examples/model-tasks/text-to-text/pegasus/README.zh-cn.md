# PEGASUS 摘要示例

本示例使用 `google/pegasus-xsum` 将新闻风格的文章压缩为单句抽象摘要，通过 model-compose 的 `text-to-text` 任务运行。PEGASUS 的 gap-sentences 预训练目标与抽象摘要高度一致，XSum 微调进一步让它倾向于极短、极度抽象的摘要。

## 概述

- **架构**: `pegasus` (seq2seq transformer)
- **模型**: [`google/pegasus-xsum`](https://huggingface.co/google/pegasus-xsum) (约 5.68 亿参数)
- **许可证**: Apache-2.0
- **优点**: 生成简洁的一句话摘要；特别适合新闻文章输入
- **限制**: 输入上限 512 token（更长文章会被截断）；未做指令微调，只能做摘要（无法翻译或问答）

## 准备

- 已安装 model-compose 并加入 PATH
- 约 2 GB 磁盘用于检查点，建议 8 GB 以上内存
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
  -d '{"input": {"text": "<此处填入新闻文章正文>"}}'
```

或打开 http://localhost:8081 的 Gradio 界面并粘贴文章。

## 工作流

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `text` | text | 是 | 需要摘要的文章或段落 (最多 512 token) |

输出：

| 字段 | 类型 | 说明 |
|------|------|------|
| `summary` | text | 一句话的抽象摘要 |

## 提示

- PEGASUS-XSum 针对 BBC XSum 数据集的极端摘要风格训练，通常只给出一句话。如需多句摘要，可改用 `google/pegasus-cnn_dailymail` 或 BART 示例 (`facebook/bart-large-cnn`)。
- 本配置的输入上限为 512 token。处理更长文档时请先按逻辑切分，再分别摘要或做分层摘要。
- `num_beams: 8` 搭配 `length_penalty: 0.8` 是 PEGASUS 作者公开的 XSum 配方，倾向于短而高质量的输出。
- `architecture: pegasus` 会启用 PEGASUS 专用的 tokenizer 与解码默认值。切换到其他 `google/pegasus-*` 检查点时请保持该行不变。
