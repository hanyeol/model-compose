# 文本嵌入示例 (SFR-Embedding-Mistral)

本示例使用 Salesforce 的 SFR-Embedding-Mistral 在本地生成文本嵌入。这是一个基于 Mistral-7B、针对高质量检索与语义搜索微调的嵌入模型,在 MTEB 英文检索榜单上长期位居前列。

## 前置条件

- 已安装 model-compose 并加入 PATH
- **强烈建议配备 16GB 以上显存的 GPU** (SFR-Embedding-Mistral 是 7B 参数模型);CPU 推理可行但非常慢
- 系统内存:若使用 CPU,建议 32GB 以上
- 首次下载模型 (~14GB) 需要网络连接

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
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入文本
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## 组件说明

- **模型**: [Salesforce/SFR-Embedding-Mistral](https://huggingface.co/Salesforce/SFR-Embedding-Mistral)
- **系列**: Mistral-7B 骨干 + sentence-transformers mean-pooling 池化头
- **参数量**: 约 7B (远重于一般的 sentence-transformer 编码器)
- **输出维度**: 4096
- **最大序列长度**: 32,768 tokens
- **适用场景**: 高精度语义搜索、RAG 密集检索、聚类、再排序特征
- **许可证**: CC-BY-NC-4.0 (仅限研究 / 非商业用途 — 商用前请务必确认)

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 4096 维浮点数组 |

## 提示

- **为何使用 7B 嵌入模型**: SFR-Embedding-Mistral 用算力换取质量,比 MiniLM 量级的编码器昂贵得多,但在 MTEB 检索榜单上接近 SOTA。当检索质量成为瓶颈时值得使用。
- **显存预算**: fp16 下约需 14GB。A10、L4、RTX 4090 或拥有充足统一内存的 Apple Silicon 都是合理选择。若要在更小的 GPU 上运行,则需量化 (int8 / int4)。
- **归一化**: 下游相似度通常假设 L2 归一化向量。若向量库不会自动归一化,请在索引 / 查询时手动归一化。
- **轻量替代**:
  - `BAAI/bge-small-en-v1.5` — ~33M 参数,384 维,非常快
  - `BAAI/bge-base-en-v1.5` — 110M 参数,768 维,稳健基线
  - `sentence-transformers/all-mpnet-base-v2` — 110M 参数,768 维,经典之选

## 故障排查

- **内存不足**: 切换到更小的嵌入模型,或以 8-bit / 4-bit 精度加载 SFR-Embedding-Mistral。
- **首次请求很慢**: 首次下载权重 (~14GB) 并加载需要数分钟,之后的请求会复用缓存。
- **许可证问题**: SFR-Embedding-Mistral 采用 CC-BY-NC-4.0。如需商用,请选择许可证更宽松的模型如 BGE 或 E5。
