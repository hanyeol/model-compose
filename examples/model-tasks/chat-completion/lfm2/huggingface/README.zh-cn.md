# 使用 LFM2.5 的聊天完成示例（HuggingFace）

此示例使用 HuggingFace 驱动的内置 `chat-completion` 任务在本地运行 Liquid AI 的 **LFM2.5-2.6B** 聊天模型。

## 概述

1. **本地 LFM2.5 模型**：通过 HuggingFace transformers 加载 `LiquidAI/LFM2.5-2.6B`。
2. **对话格式**：接收 `system` 提示和 `user` 提示，返回完整的助手回复。
3. **无需外部 API**：首次下载权重后全部在本机运行。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 `PATH` 中可用。
- HuggingFace 账户；LFM2.5 模型卡可能需要在 HuggingFace 上点击申请访问。如果配置了令牌，请导出 `HF_TOKEN`。
- 强烈推荐 GPU。约 2.6B 参数在 bfloat16 下通常需要约 6-8GB 显存；RAM 充足时也可在 CPU 上较慢运行。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/lfm2/huggingface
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

- **家族**：Liquid AI LFM2.5 —— Liquid Foundation Model 系列的第二大主代。
- **仓库**：`LiquidAI/LFM2.5-2.6B`（instruction-tuned）。
- **参数规模**：约 2.6B。
- **显存需求**：bfloat16 下约 6-8GB，可装入单张消费级 GPU；在 RAM ≥ 8GB 的 CPU 上也能以较慢速度运行。
- **许可证**：Liquid AI 开放许可证（详见模型卡）。
- **主要特性**：混合 Liquid 架构骨干，面向边缘与单 GPU 硬件高效，支持长上下文，同规模下指令跟随能力突出。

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

- **下载模型时 401 / 访问拒绝**：尚未完成 HuggingFace 的访问申请流程，或缺少 `HF_TOKEN`。
- **显存不足**：降低精度或改用 LFM 系列中更小的模型。
- **首次运行较慢**：初始权重下载有数 GB。
