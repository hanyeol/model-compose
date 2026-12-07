# FLAN-T5 Text-to-Text 示例

本示例通过 `text-to-text` 模型任务运行 `google/flan-t5-base`，以响应任意自然语言指令。FLAN-T5 是经过指令微调的 T5 变体，同一检查点即可处理摘要、翻译、问答以及其他短文本转换 —— 具体任务直接写在 prompt 中即可。

## 概述

- **架构**: `t5` (encoder-decoder seq2seq)
- **模型**: [`google/flan-t5-base`](https://huggingface.co/google/flan-t5-base) (约 2.5 亿参数)
- **许可证**: Apache-2.0
- **优点**: 小体量下的通用指令执行能力；可完全离线，支持 CPU 运行
- **限制**: 本配置下输入 512 token / 输出 256 token；不是聊天模型（没有 system prompt 或多轮对话）

## 准备

- 已安装 model-compose 并加入 PATH
- 约 1 GB 磁盘用于检查点，4 GB 以上内存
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
  -d '{"input": {"prompt": "Translate English to German: The weather is nice today."}}'
```

或打开 http://localhost:8081 的 Gradio 界面输入 prompt。

### prompt 示例

- `summarize: <段落>`
- `translate English to French: <句子>`
- `answer the question: What is the capital of Australia?`
- `classify the sentiment of this review: <评论文本>`

## 工作流

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `prompt` | text | 是 | 希望 FLAN-T5 响应的指令与内容 |

输出：

| 字段 | 类型 | 说明 |
|------|------|------|
| `response` | text | 模型生成的回答 |

## 提示

- 本示例采用确定性解码（`do_sample: false`，beam 为 4）。若需更多样化的输出，可在 `params:` 下切换为 `do_sample: true` 并调整 `temperature` / `top_p`。
- 处理更长段落时，可将 `max_input_length` 提高至 512（该检查点 T5 位置嵌入上限），或改用 `flan-t5-large` / `flan-t5-xl`。
- FLAN-T5 共享 T5 实现，`architecture` 保留为 `t5` 或 `auto` 都能正常工作。
- 若仅需翻译管道，姐妹示例 Marian 和 mBART 更快、更轻量。
