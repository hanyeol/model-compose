# MiniMax M3 (vLLM) 聊天补全示例

本示例演示如何使用内置的 **vLLM** 驱动运行 `chat-completion` 任务,将 **MiniMax M3** 模型加载到专用虚拟环境中并生成聊天响应。

## 概览

该工作流执行非流式聊天补全:

1. **vLLM 引擎**: 模型由 vLLM 在隔离的 `virtualenv` 运行时中加载,从而避免 vLLM 的依赖污染 model-compose 主环境。
2. **MiniMax M3**: `MiniMaxAI/MiniMax-M3` 是 MiniMax AI 发布的长上下文混合专家(MoE)聊天模型,针对推理与指令跟随进行了调优。
3. **标准聊天格式**: 接收 `system` 提示和 `user` 提示,并以一整块形式返回完整响应。

## 准备工作

### 先决条件

- 已安装 model-compose 且在 `PATH` 中可用。
- 必须具备显存充足的 CUDA GPU。MiniMax M3 是较大的 MoE 模型,强烈推荐多 GPU 主机。
- vLLM 主要面向 Linux + NVIDIA;macOS/纯 CPU 环境无法运行本示例。
- Python 3.10+(用于构建虚拟环境)。

### 环境

1. 进入示例目录:
   ```bash
   cd examples/model-tasks/chat-completion/minimax-m3/vllm
   ```

2. 首次运行时,组件会自动创建 `.venv/vllm`、在其中安装 vLLM 并下载 MiniMax M3 权重。无需手动配置。

## 运行方式

1. **启动服务:**
   ```bash
   model-compose up
   ```

2. **运行工作流:**

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "你是一个乐于助人的 AI 助手。",
         "user_prompt": "请总结混合专家模型的架构。"
       }
     }'
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入系统提示和用户提示
   - 点击 "Run Workflow" 按钮

   **使用 CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "你是一个乐于助人的 AI 助手。",
     "user_prompt": "请总结混合专家模型的架构。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (vLLM)
- **Type**: `model` 组件,`task: chat-completion`,`driver: vllm`
- **Model**: `MiniMaxAI/MiniMax-M3` — 来自 MiniMax AI 的 MoE 聊天模型
- **主要特性**: 长上下文窗口、在数学与代码基准上的强推理能力
- **许可证**: 请查阅 Hugging Face Hub 上的模型卡
- **Runtime**: 位于 `.venv/vllm` 的 `virtualenv` — vLLM 仅安装在这里
- **引擎选项**:
  - `max_model_len: 2048` — 上下文窗口上限
  - `gpu_memory_utilization: 0.9` — 引擎可占用的 GPU 显存比例

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 否 | 设定助手行为的系统消息 |
| `user_prompt` | text | 是 | 助手需要响应的用户轮次 |

### 输出格式

| 字段 | 类型 | 说明 |
|-------|------|-------------|
| `generated` | text | 作为单一字符串返回的完整助手响应 |

## 自定义

### 更大的上下文窗口

```yaml
component:
  options:
    max_model_len: 32768
```

### 采样参数

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

## 故障排查

- **CUDA 显存不足**: 降低 `gpu_memory_utilization` 或 `max_model_len`,或在多 GPU 间启用张量并行。
- **首次运行较慢**: vLLM 的安装及大规模 MoE 权重下载在首次启动时发生,后续运行将复用缓存。
- **vLLM 安装失败**: 请确认 CUDA 工具链是否在 vLLM 发行说明中所支持的范围内。
