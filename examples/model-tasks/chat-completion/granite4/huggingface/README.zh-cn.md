# 使用 Granite 4.2 的聊天完成示例（HuggingFace）

此示例使用 HuggingFace 驱动的内置 `chat-completion` 任务在本地运行 IBM 的 **Granite 4.2 8B** 聊天模型。

## 概述

1. **本地 Granite 模型**：通过 HuggingFace transformers 加载 `ibm-granite/granite-4.2-8b`。
2. **对话格式**：接收 `system` 提示和 `user` 提示，返回完整的助手回复。
3. **无需外部 API**：首次下载权重后全部在本机运行。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 `PATH` 中可用。
- HuggingFace 账户；Granite 4.2 模型卡可能需要接受 IBM 许可证。如下载需要鉴权，请导出 `HF_TOKEN`。
- 强烈推荐 GPU。约 8B 参数在 bfloat16 下通常需要约 16GB 显存，启用 4-bit 量化后约 6-8GB。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/granite4/huggingface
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

- **家族**：IBM Granite 4.2 —— IBM 面向企业的开放基础模型系列。
- **仓库**：`ibm-granite/granite-4.2-8b`（instruction-tuned）。
- **参数规模**：约 8B。
- **显存需求**：bfloat16 下约 16GB；启用 4-bit 量化后约 6-8GB。
- **许可证**：Apache 2.0（请在模型卡确认）。
- **主要特性**：代码和企业文档场景表现强、基于 IBM 精选数据训练、支持长上下文、具备与 IBM agent 栈对齐的 tool-use 能力。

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

- **下载模型时 401 / 访问拒绝**：尚未接受 Granite 许可证，或缺少 `HF_TOKEN`。
- **显存不足**：启用 4-bit 量化或改用更小规模的 Granite 模型。
- **首次运行较慢**：初始权重下载约 16GB。
