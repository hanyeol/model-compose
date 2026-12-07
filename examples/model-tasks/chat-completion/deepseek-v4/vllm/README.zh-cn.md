# 使用 DeepSeek V4.1 Flash 的聊天补全（vLLM）

本示例通过隔离虚拟环境中的 vLLM 运行混合专家（MoE）聊天模型 **DeepSeek V4.1 Flash**。

## 概述

1. **vLLM 引擎**：模型在 `.venv/vllm` 内由 vLLM 加载，重量级依赖不会污染主环境。
2. **MoE 聊天模型**：`deepseek-ai/DeepSeek-V4.1-Flash` 是 V4.1 系列的 "Flash" 层，在保留 MoE 质量的同时针对低延迟服务进行了优化。
3. **非流式聊天**：接收系统/用户提示，一次性返回完整回复。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- 支持 CUDA 的 GPU。Flash 层是 V4.1 中最小的，但仍是 MoE 模型，建议使用多 GPU 推理。可舒适服务至少需要 1-2 张 H100 级 GPU。
- 用于虚拟环境的 Python 3.10+。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/deepseek-v4/vllm
   ```

2. 首次运行时组件会自动引导 `.venv/vllm`、安装 vLLM 并下载 DeepSeek 权重。

## 运行方式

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
         "system_prompt": "你是一位乐于助人的 AI 助手。",
         "user_prompt": "请用通俗的语言解释量子计算。"
       }
     }'
   ```

   **使用 Web UI：** 打开 http://localhost:8081，填写提示，点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "你是一位乐于助人的 AI 助手。",
     "user_prompt": "请用通俗的语言解释量子计算。"
   }'
   ```

## 组件详情

### 聊天补全模型组件（vLLM）

- **家族**：DeepSeek V4.1（DeepSeek V3 的继任者，稀疏 MoE 架构）。
- **仓库**：`deepseek-ai/DeepSeek-V4.1-Flash`。
- **近似参数量**：总参数数千亿规模，每 token 只激活少量专家（Flash 是最轻量的服务层）。
- **显存**：建议多 GPU。FP8/BF16 权重无法装入单块消费级显卡。
- **许可证**：DeepSeek 许可证（研究和大多数商用场景较宽松，详见模型卡）。
- **亮点**：MoE 路由，强推理和编码得分，支持长上下文。

### 引擎选项

- `max_model_len: 2048` — 上下文窗口上限。
- `gpu_memory_utilization: 0.9` — vLLM 可占用的 GPU 显存比例。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 系统消息 |
| `user_prompt` | text | 是 | 用户消息 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 助手的完整响应 |

## 故障排查

- **加载时 OOM**：在更多 GPU 上启用张量并行，或降低 `gpu_memory_utilization` / `max_model_len`。
- **首次运行很慢**：涉及 vLLM 安装 + 大型 MoE 下载。
