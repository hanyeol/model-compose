# 使用 Muse Spark Open 的聊天完成示例（vLLM）

此示例通过 vLLM 在隔离的虚拟环境中运行大型混合专家模型 **Meta Muse Spark Open**。

## 概述

1. **vLLM 引擎**：模型由 vLLM 在 `.venv/vllm` 中加载，vLLM 的庞大依赖不会污染主环境。
2. **MoE 聊天模型**：`meta-models/Muse-Spark-Open-816B-A42B` 是 Meta "Muse" 家族的开放权重版本，总参数 816B，每 token 激活约 42B 的稀疏 MoE。
3. **非流式聊天**：接收 system 提示和 user 提示，一次性返回完整响应。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 `PATH` 中可用。
- 大规模多 GPU CUDA 环境。总参数 816B / 激活 42B 的 Muse Spark Open 在 BF16 下无法装入单节点，请规划跨多张 H100 级或 MI300 级 GPU 的 tensor-parallel 部署。
- 构建虚拟环境所需的 Python 3.10+。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/muse-spark/vllm
   ```

2. 首次运行时，组件会构建 `.venv/vllm`、安装 vLLM 并下载 Muse Spark 权重。初始下载量非常大，请准备好足够的磁盘与带宽。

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

   **使用 Web UI：** 打开 http://localhost:8081，填入提示后点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## 组件详情

### 聊天完成模型组件（vLLM）

- **家族**：Meta Muse Spark（Muse 家族的开放权重版本）。
- **仓库**：`meta-models/Muse-Spark-Open-816B-A42B`。
- **参数规模**：总参数 816B，每 token 激活约 42B（sparse MoE）。
- **显存需求**：仅支持多节点 / 多 GPU，无法装入单张消费级或工作站 GPU。
- **许可证**：Meta Muse 社区许可证（商业用途请查阅模型卡）。
- **主要特性**：expert 池大但激活成本低、推理与多语言表现强、支持长上下文。

### 引擎选项

- `max_model_len: 2048` —— 上下文窗口上限。
- `gpu_memory_utilization: 0.9` —— vLLM 可占用的 GPU 显存比例。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | 文本 | 否 | system 消息 |
| `user_prompt` | 文本 | 是 | user 轮次 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | 文本 | 完整的助手响应 |

## 故障排查

- **加载时 OOM**：在更多 GPU 上扩大 tensor-parallel 并行度，或降低 `gpu_memory_utilization` / `max_model_len`。
- **首次运行较慢**：首次需要安装 vLLM 并下载非常大的 MoE 权重。
- **Expert routing 警告**：vLLM 版本必须支持 Muse MoE 架构；若模型加载失败请升级 vLLM。
