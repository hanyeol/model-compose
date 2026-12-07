# BGE 文本嵌入示例

本示例使用 BAAI 的 BGE（BAAI General Embedding）模型在本地生成文本嵌入。BGE 嵌入针对英文检索做了优化，在 MTEB 基准测试中长期名列前茅。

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

- **系列**：BGE（BAAI General Embedding）
- **仓库**：[BAAI/bge-base-en-v1.5](https://huggingface.co/BAAI/bge-base-en-v1.5)
- **输出维度**：768
- **最大序列长度**：512 tokens
- **语言**：英文（另有多语言变体）
- **许可证**：MIT

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

为获得最佳检索效果，请在查询前加上模型卡片推荐的指令字符串（例如 `Represent this sentence for searching relevant passages: `）。段落（passage）本身无需添加前缀，直接嵌入即可。

## 故障排除

- **内存不足**：改用更小的变体，如 `BAAI/bge-small-en-v1.5`。
- **首次请求较慢**：首次下载模型（约 430MB）和加载需要一分钟左右，后续运行会复用缓存。
- **相似度分数不一致**：确保整个流水线中查询与段落采用一致的前缀约定。
