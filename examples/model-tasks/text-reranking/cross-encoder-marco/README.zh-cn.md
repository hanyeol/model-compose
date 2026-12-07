# 文本重排序模型任务示例 — MS MARCO MiniLM L-6

本示例演示如何使用 model-compose 的内置 `text-reranking` 任务与 HuggingFace transformers，通过轻量级 `cross-encoder/ms-marco-MiniLM-L-6-v2` 交叉编码器对候选文本列表相对于查询进行重排序。

## 概述

重排序器将查询和每个候选文本一起读取，生成精确的相关性分数 — 比双编码器的独立嵌入点积精确得多。典型的"检索后重排序"模式为：

1. 使用快速双编码器或 BM25 检索前 100 个候选
2. 用交叉编码器对这 100 个进行重排序，得到真正的前 5 或前 10
3. 将重排序后的上下文输入 LLM

### 关于 MS MARCO MiniLM L-6 v2

- **开发者**：UKP Lab / sentence-transformers 团队
- **架构**：MiniLM 交叉编码器（约 22M 参数，6 层）
- **训练数据**：MS MARCO passage ranking 数据集
- **语言**：英语（单语）
- **最大输入长度**：每个（查询 + 文本）对 512 个 token
- **许可证**：Apache 2.0
- **优势**：超轻量（约 90MB）、CPU 上运行迅速、在英语段落排序任务中久经考验

## 先决条件

- 已安装 model-compose 并在 PATH 中可用
- ~4GB RAM（CPU 足够；此规模无需 GPU）
- 磁盘空间：模型权重约 ~90MB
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
- **模型**：`cross-encoder/ms-marco-MiniLM-L-6-v2`
- **并发**：`max_concurrent_count: 1`（小模型；串行执行简单且足够）

### 输入参数

| 参数 | 类型 | 必需 | 默认值 | 描述 |
|------|------|------|--------|------|
| `query` | text | 是 | - | 用于对候选文本评分的查询 |
| `texts` | text[] | 是 | - | 要重排序的候选文本 |
| `top_k` | integer | 否 | 5 | 返回的前几个结果数 |

### 输出

工作流返回 `ranked` 作为 `{ "index": int, "score": float }` 对象的数组，按分数降序排列。`index` 指向输入 `texts` 数组中的位置 — 据此连接以恢复原始载荷。

## 故障排除

1. **非英语查询质量较差**：此模型仅支持英语 — 多语言重排序请使用 `bge-reranker-v2-m3`、`jina-reranker-v2-base-multilingual` 或 `Qwen3-Reranker-0.6B`。
2. **超过 512 token 的文本**：模型上下文为每对（查询、文本）512 token；更长的输入将被截断 — 考虑对长段落进行预分块。
3. **模型下载失败**：检查互联网连接和 ~100MB 可用空间。
4. **分数范围混淆**：MS MARCO 分数是原始 logits（不是 0-1 概率）— 相对比较，而非绝对值。
