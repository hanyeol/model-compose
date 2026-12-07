# 文本重排序模型任务示例 — Jina Reranker v2 多语言

本示例演示如何使用 model-compose 的内置 `text-reranking` 任务与 HuggingFace transformers，通过 Jina AI 的 `jina-reranker-v2-base-multilingual` 交叉编码器对候选文本列表相对于查询进行重排序。

## 概述

重排序器将查询和每个候选文本一起读取，生成精确的相关性分数 — 比双编码器的独立嵌入点积精确得多。典型的"检索后重排序"模式为：

1. 使用快速双编码器或 BM25 检索前 100 个候选
2. 用交叉编码器对这 100 个进行重排序，得到真正的前 5 或前 10
3. 将重排序后的上下文输入 LLM

### 关于 Jina Reranker v2 多语言

- **开发者**：Jina AI
- **架构**：基于 XLM-RoBERTa 的交叉编码器（约 278M 参数）
- **语言**：100+ 种语言，具备强大的跨语言检索能力
- **最大输入长度**：每个（查询 + 文本）对 1024 个 token
- **许可证**：CC-BY-NC-4.0（研究 / 非商业；商业许可证可从 Jina 获取）
- **优势**：快速轻量、出色的多语言质量、兼容 flash-attention

## 先决条件

- 已安装 model-compose 并在 PATH 中可用
- ~8GB RAM（GPU 可选但推荐）
- 磁盘空间：模型权重约 ~1.1GB
- 一次性模型下载所需的互联网连接

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **调用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "query": "What is the capital of France?",
         "texts": [
           "Paris is the capital and most populous city of France.",
           "Berlin is the capital of Germany.",
           "The Eiffel Tower is located in Paris.",
           "Tokyo is the capital of Japan."
         ],
         "top_k": 2
       }
     }'
   ```

3. **Web UI：** 打开 http://localhost:8081 并输入查询、文本和 `top_k`。

4. **CLI：**
   ```bash
   model-compose run --input '{"query": "...", "texts": ["..."], "top_k": 3}'
   ```

## 组件详情

- **类型**：使用 `text-reranking` 任务的 Model 组件
- **驱动**：`huggingface`
- **模型**：`jinaai/jina-reranker-v2-base-multilingual`
- **并发**：`max_concurrent_count: 1` 以限制 GPU 内存

### 输入参数

| 参数 | 类型 | 必需 | 默认值 | 描述 |
|------|------|------|--------|------|
| `query` | text | 是 | - | 用于对候选文本评分的查询 |
| `texts` | text[] | 是 | - | 要重排序的候选文本 |
| `top_k` | integer | 否 | 5 | 返回的前几个结果数 |

### 输出

工作流返回 `ranked` 作为 `{ "index": int, "score": float }` 对象的数组，按分数降序排列。`index` 指向输入 `texts` 数组中的位置 — 据此连接以恢复原始载荷。

## 故障排除

1. **内存不足**：降低 `batch_size` 或通过 `max_input_length` 截断长文本。
2. **模型下载失败**：检查互联网连接和 ~1.1GB 可用空间。
3. **推理缓慢**：使用 `device: cuda:0`（或 Apple Silicon 上的 `mps`）启用 GPU。
4. **超过 1024 token 的文本**：模型原生上下文为每对（查询、文本）1024 token，更长的输入将被截断。
5. **许可证检查**：Jina Reranker v2 为 CC-BY-NC-4.0 — 生产使用前需从 Jina AI 获取商业许可证。
