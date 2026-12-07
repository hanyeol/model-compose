# 使用 Reflection Beam-1.0 的 Chat Completion (HuggingFace)

本示例通过内置的 HuggingFace `chat-completion` task 运行 Reflection 的 Beam-1.0-501B-A23B 对话模型。

## 概述

此工作流执行非流式 chat completion：

1. **本地 Chat 模型**：使用 HuggingFace transformers 在本地运行预训练的 Beam-1.0 模型。
2. **对话格式**：支持用于结构化对话的 `system` 和 `user` 消息角色。
3. **自动模型管理**：首次使用时自动下载并缓存模型。
4. **远程代码**：仓库附带自定义 MoE 建模类，因此在 `model-compose.yml` 中设置了 `trust_remote_code: true`。仅在你信任仓库发布者时启用。

## 准备工作

### 先决条件

- model-compose 已安装并在 PATH 中可用。
- 需要相当强的硬件。Beam-1.0 是一个总参数 501B、每 token 约 23B 激活参数的混合专家模型。全精度推理实际上需要多 GPU（例如 8x H100 80GB）或激进的量化。
- 带有 `transformers` 和 `torch` 的 Python 环境（自动管理）。

### 环境配置

1. 导航到此示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/beam/huggingface
   ```

2. 除了拥有足够的显存和磁盘（数百 GB 的模型文件）之外，无需额外的环境配置。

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
         "user_prompt": "列出一篇关于语言模型自我反思局限性的简短文章的提纲。"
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
     "user_prompt": "列出一篇关于语言模型自我反思局限性的简短文章的提纲。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件
- **类型**：使用 `task: chat-completion` 的 `model` 组件（HuggingFace 驱动）
- **模型**：`reflection/Beam-1.0-501B-A23B`
- **参数量**：总 501B，每 token 激活约 23B（稀疏混合专家）
- **显存**：预计数百 GB 的权重；实用推理需要多 GPU 分片或激进量化（int4/int8）
- **许可证**：Reflection 社区许可（商用前请确认条款）
- **主要特性**：具有自我反思导向训练的大型 MoE、强推理和写作质量、长上下文对话
- **远程代码**：需要 `trust_remote_code: true` 才能加载仓库的自定义 MoE 类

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

- **远程代码错误**：确保 `model:` 下存在 `trust_remote_code: true`。否则 MoE 建模文件将无法加载。
- **内存不足**：此检查点极大。使用同一权重的量化版本、在 GPU 上进行分片，或迁移到托管推理端点。
- **首次运行较慢**：首次启动会下载数百 GB 的权重和自定义模块；请耐心等待，并确保 HuggingFace 缓存位于快速存储上。
