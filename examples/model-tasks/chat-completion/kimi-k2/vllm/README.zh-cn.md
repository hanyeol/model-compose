# 使用 Kimi K2.6 的聊天补全（vLLM）

本示例通过 vLLM 运行 Moonshot AI 的前沿级 MoE 聊天模型 **Kimi K2.6**。

> **警告：需要超大规模硬件。** Kimi K2.6 约为 1T 参数的 MoE 模型。以原生精度服务通常需要 **8 张 H200（或同级）GPU**，并配备 NVLink 及高速互联。这不是面向笔记本或工作站的示例。

## 概述

1. **vLLM 引擎**：在隔离的 `.venv/vllm` 运行时中通过 vLLM 加载模型。
2. **前沿 MoE**：`moonshotai/Kimi-K2.6` 是 Moonshot 旗舰级开放权重聊天模型。
3. **非流式聊天**：一次性返回完整回复。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- **GPU 集群**：强烈建议 8 张带 NVLink / NVSwitch 的 H200（141GB）级 GPU。H100 80GB x 8 在激进量化下或许可行，但不是原生目标。
- 存放权重需要数百 GB 空闲磁盘空间（含安全余量，约 1TB）。
- 初次下载需要高速网络。
- Python 3.10+。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/kimi-k2/vllm
   ```

2. 首次运行时组件会引导 `.venv/vllm`、安装 vLLM 并开始（非常大的）权重下载。在实际服务前，很可能需要在此示例默认值基础上进一步配置张量并行和专家并行。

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

- **家族**：Moonshot AI Kimi K2 系列。
- **仓库**：`moonshotai/Kimi-K2.6`。
- **近似参数量**：总参数约 1T（MoE），每 token 只激活一部分。
- **显存**：多节点或 8 张 H200 级服务器；无法在单 GPU 上运行。
- **许可证**：Kimi K2 社区许可证（商用条款请查看模型卡）。
- **亮点**：超长上下文，强智能体 / 工具调用能力，支持多语言。

### 引擎选项

- `max_model_len: 2048` — 保守设置；在此规模下上下文显存增长极快，提高时请谨慎。
- `gpu_memory_utilization: 0.9`。

### 输入 / 输出

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 系统消息 |
| `user_prompt` | text | 是 | 用户消息 |

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 助手的完整响应 |

## 故障排查

- **OOM / 无法加载**：几乎肯定需要更多 GPU、降低 `max_model_len`，或使用 FP8 量化检查点。
- **下载卡住**：使用可恢复传输并检查可用磁盘空间。
