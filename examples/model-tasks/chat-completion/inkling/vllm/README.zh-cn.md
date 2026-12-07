# 使用 Inkling-Small 的 Chat Completion (vLLM)

本示例通过内置的 `vllm` 驱动运行 Thinking Machines 的 Inkling-Small 对话模型，在隔离的虚拟环境中提供响应。

## 概述

此工作流执行非流式 chat completion：

1. **vLLM 引擎**：模型由 vLLM 在隔离的 `virtualenv` 运行时中加载，使其依赖树保持在主 model-compose 环境之外。
2. **紧凑型指令模型**：`thinkingmachines/Inkling-Small` 是 Thinking Machines Inkling 系列的小型层级，针对有用的对话响应进行了调优。
3. **标准 Chat 格式**：接受 `system` 提示和 `user` 提示，并以单个块返回完整响应。

## 准备工作

### 先决条件

- model-compose 已安装并在 `PATH` 中可用。
- 强烈推荐使用支持 CUDA 的 GPU。vLLM 主要针对 Linux + NVIDIA；macOS/仅 CPU 环境将无法运行此示例。
- Python 3.10+（用于构建虚拟环境）。

### 环境

1. 导航到此示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/inkling/vllm
   ```

2. 首次运行时，组件会引导创建 `.venv/vllm`，将 vLLM 安装到其中，并下载 Inkling 权重。无需手动设置。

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
         "user_prompt": "用两句话总结《麦克白》的情节。"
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
     "user_prompt": "用两句话总结《麦克白》的情节。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (vLLM)
- **类型**：使用 `task: chat-completion` 和 `driver: vllm` 的 `model` 组件
- **模型**：`thinkingmachines/Inkling-Small`
- **参数量**：约 3B dense（Inkling 系列的 Small 层级）
- **显存**：bf16/fp16 推理约 8GB
- **许可证**：Thinking Machines 社区许可（商用前请确认条款）
- **主要特性**：指令跟随、简洁有帮助的响应、低延迟推理
- **运行时**：位于 `.venv/vllm` 的 `virtualenv`
- **引擎选项**：
  - `max_model_len: 2048` — 上下文窗口上限
  - `gpu_memory_utilization: 0.9` — 引擎可占用的 GPU 内存比例

### 输入参数

| 参数 | 类型 | 必需 | 说明 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 否 | 设置助手行为的 system 消息 |
| `user_prompt` | text | 是 | 助手需要回应的 user 轮次 |

### 输出格式

| 字段 | 类型 | 说明 |
|-------|------|-------------|
| `generated` | text | 作为单个字符串的完整助手响应 |

## 自定义

### 更大的上下文窗口

```yaml
component:
  options:
    max_model_len: 8192
```

### 采样参数

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

## 故障排除

- **CUDA 内存不足**：降低 `gpu_memory_utilization`（例如 `0.7`）或 `max_model_len`。
- **首次运行较慢**：vLLM 安装和权重下载发生在首次启动时；后续运行会复用缓存。
- **vLLM 安装失败**：检查你的 CUDA 工具包是否与 vLLM 支持的范围匹配。
