# IBM Granite 嵌入示例

本示例使用 IBM 的 `granite-embedding-english-r2` 模型在本地生成文本嵌入。Granite Embedding 系列面向企业工作负载设计，具备宽松的许可条款，并注重安全性与可靠性。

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

- **系列**：IBM Granite Embedding
- **仓库**：[ibm-granite/granite-embedding-english-r2](https://huggingface.co/ibm-granite/granite-embedding-english-r2)
- **输出维度**：768
- **最大序列长度**：8,192 tokens
- **语言**：英文
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

Granite Embedding 无需指令前缀，查询与文档采用相同方式嵌入。IBM 在训练 Granite 系列时考虑了企业数据合规性，因此在受监管的行业中较为常见。

## 故障排除

- **内存不足**：可考虑更小的变体 `ibm-granite/granite-embedding-small-english-r2`。
- **首次请求较慢**：首次下载模型（约 500MB）和加载需一分钟左右，后续运行会复用缓存。
- **检索质量偏低**：确认查询与段落嵌入方式一致，且在归一化向量上计算相似度。
