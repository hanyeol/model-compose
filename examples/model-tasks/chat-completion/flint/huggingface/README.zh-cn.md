# 使用 Flint 的 Chat Completion (HuggingFace)

本示例通过内置的 HuggingFace `chat-completion` task 运行 Recursive 的 Flint 对话模型。

## 概述

此工作流执行非流式 chat completion：

1. **本地 Chat 模型**：使用 HuggingFace transformers 在本地运行预训练的 Flint 模型。
2. **对话格式**：支持用于结构化对话的 `system` 和 `user` 消息角色。
3. **自动模型管理**：首次使用时自动下载并缓存模型。
4. **远程代码**：仓库附带自定义建模代码，因此在 `model-compose.yml` 中设置了 `trust_remote_code: true`。仅在你信任仓库发布者时启用。

## 准备工作

### 先决条件

- model-compose 已安装并在 PATH 中可用。
- 有足够的系统资源来运行 Flint 权重。计划为 bf16/fp16 使用约 16GB 显存的 GPU，或在较小硬件上使用量化。
- 带有 `transformers` 和 `torch` 的 Python 环境（自动管理）。

### 环境配置

1. 导航到此示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/flint/huggingface
   ```

2. 无需额外环境配置 — 首次运行时自动下载模型及其自定义建模代码。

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
         "user_prompt": "用一个简短段落解释什么是二叉搜索树。"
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
     "user_prompt": "用一个简短段落解释什么是二叉搜索树。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件
- **类型**：使用 `task: chat-completion` 的 `model` 组件（HuggingFace 驱动）
- **模型**：`RecursiveSI/flint`
- **参数量**：约 7B dense（Flint 系列的中档发布）
- **显存**：bf16/fp16 约 16GB；int8/int4 量化更少
- **许可证**：Recursive 社区许可（商用前请确认条款）
- **主要特性**：具有研究导向训练混合的指令调优助手模型、仓库中附带的自定义建模类
- **远程代码**：需要 `trust_remote_code: true` 才能加载仓库的自定义类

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

- **远程代码错误**：确保 `model:` 下存在 `trust_remote_code: true`。否则自定义建模文件将无法加载。
- **内存不足**：使用量化检查点、降低 `max_length` 或迁移到更大的 GPU。
- **首次运行较慢**：首次启动会下载权重和仓库的 Python 模块；后续运行会复用缓存。
