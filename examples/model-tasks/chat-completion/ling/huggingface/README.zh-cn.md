# 使用 Ling-3.0-flash 的 Chat Completion (HuggingFace)

本示例通过内置的 HuggingFace `chat-completion` task 运行 inclusionAI 的 Ling-3.0-flash 对话模型，无需任何外部 API。

## 概述

此工作流执行非流式 chat completion：

1. **本地 Chat 模型**：使用 HuggingFace transformers 在本地运行预训练的 Ling-3.0-flash 模型。
2. **对话格式**：支持用于结构化对话的 `system` 和 `user` 消息角色。
3. **自动模型管理**：首次使用时自动下载并缓存模型。
4. **无需外部 API**：初次下载后完全离线的 chat completion。

## 准备工作

### 先决条件

- model-compose 已安装并在 PATH 中可用。
- 有足够的系统资源来运行 Ling-3.0-flash 权重（GPU 上 bf16/fp16 推荐约 16GB 显存，或在较小硬件上使用量化）。
- 带有 `transformers` 和 `torch` 的 Python 环境（自动管理）。

### 环境配置

1. 导航到此示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/ling/huggingface
   ```

2. 无需额外环境配置 — 首次运行时自动管理模型和依赖项。

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "给我三个写出更清晰邮件的技巧。"
       }
     }'
   ```

   **使用 Web UI：**
   - 打开 Web UI: http://localhost:8081
   - 输入 system prompt 和 user prompt
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "给我三个写出更清晰邮件的技巧。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件
- **类型**：使用 `task: chat-completion` 的 `model` 组件（HuggingFace 驱动）
- **模型**：`inclusionAI/Ling-3.0-flash`
- **参数量**：约 7B dense（Ling 3.0 系列的 Flash 层级）
- **显存**：bf16/fp16 约 16GB；int8/int4 量化后更少
- **许可证**：inclusionAI 社区许可（商用前请确认）
- **主要特性**：指令调优的对话模型、包括强中文支持的多语言覆盖、延迟优化的 Flash 层级

### 输入参数

| 参数 | 类型 | 必需 | 说明 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 否 | 定义助手角色和行为的 system 消息 |
| `user_prompt` | text | 是 | 助手需要回应的 user 消息 |

### 输出格式

| 字段 | 类型 | 说明 |
|-------|------|-------------|
| `generated` | text | 对 user 消息的助手响应 |

## 自定义

### 采样参数

```yaml
component:
  action:
    messages:
      - role: system
        content: ${input.system_prompt}
      - role: user
        content: ${input.user_prompt}
    params:
      max_length: 2048
      temperature: 0.7
      do_sample: true
```

## 故障排除

- **内存不足**：使用更小的量化、关闭其他 GPU 工作负载，或迁移到更大的显卡。
- **首次运行较慢**：初始模型下载和权重加载可能需要几分钟。
- **特定提示下质量较差**：收紧你的 system prompt 或降低 `temperature`。
