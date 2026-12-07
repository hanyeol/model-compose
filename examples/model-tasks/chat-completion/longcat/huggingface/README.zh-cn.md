# 使用 LongCat 2.0 的聊天完成示例（HuggingFace）

此示例使用 HuggingFace 驱动的内置 `chat-completion` 任务在本地运行美团的 **LongCat 2.0** 聊天模型。

## 概述

1. **本地 LongCat 模型**：通过 HuggingFace transformers 加载 `meituan-longcat/LongCat-2.0`。
2. **自定义架构**：该仓库自带模型实现代码，因此配置中启用了 `trust_remote_code: true`。
3. **对话格式**：接收 `system` 提示和 `user` 提示，返回完整的助手回复。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 `PATH` 中可用。
- HuggingFace 账户；LongCat 2.0 开放下载，但模型卡可能要求同意美团社区条款。
- 推荐 GPU。显存需求取决于所选的 LongCat 2.0 版本：较大版本建议多 GPU，中等档位在 bfloat16 下约需 16-24GB 显存。

### 关于 `trust_remote_code: true`

LongCat 2.0 仓库通过随权重一同提供的 Python 文件定义模型架构，而非仅依赖 HuggingFace transformers 内置架构。设置 `trust_remote_code: true` 可让加载器执行该代码，请仅对可信仓库启用。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/longcat/huggingface
   ```

2. 可选，导出 HuggingFace 令牌：
   ```bash
   export HF_TOKEN=hf_xxx
   ```

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **执行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "Explain quantum computing in simple terms."
       }
     }'
   ```

   **使用 Web UI：**
   - 打开 http://localhost:8081，输入提示后点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## 组件详情

### 聊天完成模型组件

- **家族**：美团 LongCat 2.0 —— 美团 LongCat 聊天模型系列的第二代。
- **仓库**：`meituan-longcat/LongCat-2.0`（instruction-tuned）。
- **参数规模**：大规模模型，具体规模取决于 LongCat 2.0 的版本（参数量以模型卡为准）。
- **显存需求**：全精度检查点建议多 GPU；中等档位在 bfloat16 下约需 16-24GB 显存。
- **许可证**：美团社区许可证（商业用途条款请查阅模型卡）。
- **主要特性**：支持长上下文、中英双语表现强、针对低成本部署优化的自定义架构。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | 文本 | 否 | 设定助手行为的 system 消息 |
| `user_prompt` | 文本 | 是 | 助手需要回应的 user 轮次 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | 文本 | 完整的助手响应 |

## 故障排查

- **`trust_remote_code` 提示或报错**：配置中已启用 `trust_remote_code: true`，请确认未被覆盖关闭，且 transformers 版本足够新以兼容仓库自带代码。
- **显存不足**：降低精度或改用更小的 LongCat 变体。
- **首次运行较慢**：初始权重下载较大。
