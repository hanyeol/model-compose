# GTE 文本嵌入示例

本示例使用阿里巴巴达摩院的 GTE（General Text Embeddings）模型在本地生成文本嵌入。GTE 使用多样化的文本对进行训练，在检索、聚类、语义相似度等任务上均有稳定表现。

## 前置条件

- 已安装 model-compose 并可在 PATH 中使用
- 运行嵌入模型所需的系统资源（建议 4GB 以上内存）
- 首次下载模型所需的网络连接

## 运行方式

1. 启动服务：
   ```bash
   model-compose up
   ```

2. 运行工作流：

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入参数
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## 组件详情

- **系列**：GTE（General Text Embeddings）
- **仓库**：[thenlper/gte-base](https://huggingface.co/thenlper/gte-base)
- **输出维度**：768
- **最大序列长度**：512 tokens
- **语言**：英文（另有多语言变体）
- **许可证**：MIT

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

GTE 无需指令前缀，查询和文档采用相同方式嵌入。对于非对称检索场景，对归一化嵌入直接计算余弦相似度即可获得较好效果。如需在质量与延迟之间权衡，可切换到更小的 `gte-small` 或更大的 `gte-large`。

## 故障排除

- **内存不足**：改用更轻量的 `thenlper/gte-small`。
- **首次请求较慢**：首次下载模型（约 430MB）和加载需一分钟左右，后续运行会复用缓存。
- **相似度分数偏低**：在计算余弦相似度前确认嵌入已归一化。
