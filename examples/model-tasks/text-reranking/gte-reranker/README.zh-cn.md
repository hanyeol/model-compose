# 文本重排示例 (GTE Reranker ModernBERT Base)

本示例使用阿里巴巴的 GTE Reranker ModernBERT Base 在本地对候选文本相对于查询进行重排。该模型基于 ModernBERT 骨干的 cross-encoder,面向 RAG 与搜索管线提供比大型多语言重排器更低的延迟,同时支持长上下文重排。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 base 规模 cross-encoder 的足够资源 (建议 4GB 以上 RAM,GPU 可选)
- 首次下载模型 (~600MB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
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

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入查询、候选文本与 `top_k`
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{
     "query": "What is the capital of France?",
     "texts": ["Paris is the capital of France.", "Berlin is the capital of Germany."],
     "top_k": 2
   }'
   ```

## 组件说明

- **模型**: [Alibaba-NLP/gte-reranker-modernbert-base](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base)
- **系列**: 基于 ModernBERT 编码器的 GTE 重排器 (cross-encoder)
- **参数量**: 约 150M
- **最大输入长度**: 8192 tokens (ModernBERT 支持长上下文)
- **语言**: 主要为英语 (ModernBERT 以英语为中心)
- **适用场景**: RAG 检索的二级重排、搜索结果精修、成对相关性打分
- **许可证**: Apache-2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `ranked` | object[] | 按相关性降序排列的 Top-K `{index, score}` 条目 |

`index` 指向输入 `texts` 数组中的位置 — 如需恢复文档元数据请基于它做关联。

## 提示

- **与 BGE Reranker v2 m3 的取舍**: GTE / ModernBERT 单对处理更快,尤其是在 CPU 上,英语表现突出。若需较强多语言支持,请选 `BAAI/bge-reranker-v2-m3`。
- **无需切分的长上下文**: ModernBERT 的 8k 上下文让你能直接重排较长段落,无需 BERT 时代重排器那种 512 token 的截断。
- **在管线中的位置**: 先用快速 bi-encoder 或 BM25 检索前 100 个候选,再把这 100 个交给重排器 — 不要对整个语料库跑 cross-encoder。
- **替代模型**:
  - `Alibaba-NLP/gte-reranker-modernbert-large` — 更大更准 (若该仓库对你可用)
  - `BAAI/bge-reranker-base` / `bge-reranker-v2-m3` — 多语言选项
  - `cross-encoder/ms-marco-MiniLM-L-6-v2` — 超轻量、仅英语

## 故障排查

- **分数非常接近**: cross-encoder 输出是未归一化 logits,其绝对值并非概率。请只比较相对顺序,不要看原始大小。
- **长段落速度慢**: ModernBERT 的注意力仍然随序列长度增长。请截断输入或在 CPU 上减少每次请求的对数。
- **索引越界**: 确保传入的 `top_k` 不大于 `len(texts)`;重排器最多返回 `len(texts)` 个条目。
