# Snowflake Arctic Embed 示例

本示例使用 Snowflake 的 Arctic Embed 模型在本地生成文本嵌入。v2.0 系列为多语言模型，针对企业检索场景做了优化，在保持较高准确率的同时具备良好的推理效率。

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

- **系列**：Snowflake Arctic Embed
- **仓库**：[Snowflake/snowflake-arctic-embed-m-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0)
- **输出维度**：768
- **最大序列长度**：8,192 tokens
- **语言**：多语言（100 多种）
- **许可证**：Apache 2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由 768 个浮点数组成的数组，表示文本嵌入 |

## 使用建议

Arctic Embed v2.0 用于检索时建议在查询前拼接简短的指令前缀（参见模型卡片）。文档直接嵌入即可。`m` 版本在质量与延迟之间较为均衡，如需更高精度可使用 `l` 版本。

## 故障排除

- **内存不足**：改用更小的 `Snowflake/snowflake-arctic-embed-s`。
- **首次请求较慢**：首次下载模型（约 550MB）和加载需一分钟左右。
- **检索结果不一致**：确认查询一致地带有指令前缀，而文档未带前缀。
