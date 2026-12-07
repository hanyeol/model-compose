# Stella 文本嵌入示例

本示例使用 NovaSearch 的 Stella 模型在本地生成文本嵌入。Stella 基于蒸馏后的 Transformer 主干，是一款性能稳健的英文嵌入模型，在 MTEB 的检索与分类任务上表现突出。

## 前置条件

- 已安装 model-compose 并可在 PATH 中使用
- 运行嵌入模型所需的系统资源（建议 8GB 以上内存）
- 首次下载模型所需的网络连接
- 该模型包含自定义建模代码，`model-compose.yml` 中已启用 `trust_remote_code`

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

- **系列**：Stella（NovaSearch）
- **仓库**：[NovaSearch/stella_en_400M_v5](https://huggingface.co/NovaSearch/stella_en_400M_v5)
- **输出维度**：1024（支持 Matryoshka 截断到 256/512/768）
- **最大序列长度**：8,192 tokens
- **语言**：英文
- **许可证**：MIT

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 由浮点数组成的数组，表示文本嵌入 |

## 使用建议

Stella 支持指令感知编码。用于检索时，只需在查询上应用模型卡片推荐的检索提示词即可。Matryoshka 结构允许无需重新训练，就可以截断向量以适配更低维度的存储。

## 故障排除

- **下载时需要 trust_remote_code**：示例已设置 `trust_remote_code: true`，请保持开启以加载 Stella 的自定义建模文件。
- **内存不足**：降低 `max_concurrent_count`，或改用更低精度 dtype 以及更低的嵌入维度。
- **首次请求较慢**：首次下载模型（约 1.6GB）和加载可能需要数分钟。
