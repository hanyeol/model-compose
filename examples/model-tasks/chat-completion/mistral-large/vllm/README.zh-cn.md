# 使用 Mistral Large 4 的聊天补全（vLLM）

本示例通过 vLLM 运行 Mistral AI 的超大 MoE 聊天模型 **Mistral-Large-4-1T-A52B**。

> **需要超大规模硬件。** Mistral Large 4 约为 **1T 参数 MoE，每 token 约 52B 激活**。现实服务需要 **8 卡 H100/H200 服务器** 或同等规模的多节点部署。

## 概述

1. **vLLM 引擎**：在 `.venv/vllm` 中由 vLLM 加载模型。
2. **Trust Remote Code**：此模型附带自定义建模代码，组件中已启用 `trust_remote_code: true`。
3. **非流式聊天**：一次性返回完整回复。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- **GPU 集群**：推荐 8 张带 NVLink 的 H100 80GB / H200 141GB 级 GPU。单块消费级 GPU 无法运行。
- 权重需要 ~1TB+ 空闲磁盘。
- 用于虚拟环境的 Python 3.10+。
- 在 HuggingFace 接受 Mistral 许可并导出 `HF_TOKEN`（仓库通常门控）。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/mistral-large/vllm
   ```

2. 导出 token：
   ```bash
   export HF_TOKEN=hf_xxx
   ```

   首次运行时组件会自动引导 `.venv/vllm`、安装 vLLM 并下载模型。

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

   **使用 Web UI：** 打开 http://localhost:8081。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "你是一位乐于助人的 AI 助手。",
     "user_prompt": "请用通俗的语言解释量子计算。"
   }'
   ```

## 组件详情

### 聊天补全模型组件（vLLM）

- **家族**：Mistral Large 4（Mistral 旗舰系列第四代，MoE 架构）。
- **仓库**：`mistralai/Mistral-Large-4-1T-A52B`。
- **近似参数量**：总参数约 1T，每 token 约 52B 激活（MoE）。
- **显存**：多 GPU / 多节点；强烈推荐 FP8 或同级量化。
- **许可证**：Mistral AI 许可证（门控，商用条款请查看模型卡）。
- **亮点**：超长上下文，强多语言 + 推理表现，附带自定义建模代码（`trust_remote_code: true`）。

### 引擎选项

- `max_model_len: 2048` — 保守默认值，提高请谨慎。
- `gpu_memory_utilization: 0.9`。
- `trust_remote_code: true` — 架构定义位于模型仓库中，需在模型块启用。

### 输入 / 输出

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 系统消息 |
| `user_prompt` | text | 是 | 用户消息 |

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 助手的完整响应 |

## 故障排查

- **加载时 OOM**：在更多 GPU 上启用张量 + 专家并行，或使用量化变体。
- **下载极慢 / 卡住**：使用可恢复传输并检查磁盘空间。
- **`trust_remote_code` 错误**：确认该标志已在模型块启用；此架构必须开启。
