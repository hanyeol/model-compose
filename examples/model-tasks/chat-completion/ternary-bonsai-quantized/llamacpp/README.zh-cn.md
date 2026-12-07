# 使用 Ternary Bonsai 2 的聊天完成示例（llama.cpp，GGUF）

此示例通过 model-compose 内置的 `llamacpp` 驱动，在本地运行 Prism ML 的 ternary 量化聊天模型 **Ternary Bonsai 2 9B**。

## 概述

1. **llama.cpp 后端**：直接从 HuggingFace 加载 GGUF 格式的量化检查点。
2. **三值量化**：Ternary Bonsai 2 在训练时使用三值 {-1, 0, +1} 权重，可实现极致压缩。
3. **OpenAI 兼容聊天格式**：支持 system/user 消息角色。
4. **无需外部 API**：完全离线的聊天推理。

## 重要：仅官方支持 Q2_0

`prism-ml/Ternary-Bonsai-2-9B-gguf` 仓库发布了多个量化版本：

- **`Q2_0`** —— 标准 2-bit GGUF 量化。**这是原生 `llama-cpp-python` 唯一可以加载的量化**，也是本示例所使用的文件。
- **`PQ2_0` / `PTQ1_0`** —— Prism ML 专有的三值打包量化，需要 Prism 的定制内核 fork；使用主线 `llama-cpp-python` 包将无法加载。

若需要更小的 `PQ2_0` 或 `PTQ1_0` 文件，必须从 Prism 的 fork 构建 llama.cpp 并安装匹配的 `llama-cpp-python`；该路径不在本示例范围内。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用。
- 已安装 `llama-cpp-python`（见下方）。
- 对 `prism-ml/Ternary-Bonsai-2-9B-gguf` 的 HuggingFace 访问权限。

### 安装 llama-cpp-python

```bash
# 仅 CPU
pip install llama-cpp-python

# macOS Metal（Apple Silicon）
CMAKE_ARGS="-DLLAMA_METAL=on" pip install llama-cpp-python

# CUDA（NVIDIA GPU）
CMAKE_ARGS="-DLLAMA_CUDA=on" pip install llama-cpp-python
```

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/ternary-bonsai-quantized/llamacpp
   ```

2. 驱动在首次运行时会从 HuggingFace 下载 `ternary-bonsai-2-9b-Q2_0.gguf`。若仓库需要鉴权，请导出 `HF_TOKEN`。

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
         "user_prompt": "Explain what ternary quantization means."
       }
     }'
   ```

   **使用 Web UI：** 打开 http://localhost:8081，填入提示后点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain what ternary quantization means."
   }'
   ```

## 组件详情

### 聊天完成模型组件（llama.cpp）

- **家族**：Prism ML Ternary Bonsai 2 —— 三值训练聊天模型系列的第二代。
- **仓库**：`prism-ml/Ternary-Bonsai-2-9B-gguf`。
- **所用文件**：`ternary-bonsai-2-9b-Q2_0.gguf`（标准 GGUF，与原生 llama.cpp 兼容）。
- **参数规模**：总参数约 9B。
- **显存 / 内存**：Q2_0 文件较小（磁盘约 2-3GB），CPU 推理约需 4GB 内存，或在 Metal/CUDA 卸载下使用较低端 GPU 即可。
- **许可证**：Prism ML 开放许可证（详见模型卡）。
- **主要特性**：三值 {-1, 0, +1} 权重训练在激进量化下仍能保持较好质量；使用定制的 PQ2_0 / PTQ1_0 量化（需 Prism fork）可进一步压缩体积。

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

- **加载时出现 `unknown model architecture` / 静默崩溃**：很可能选择了 `PQ2_0` 或 `PTQ1_0` 文件；请改回 `Q2_0`，或安装 Prism 的定制 llama.cpp fork。
- **下载模型时 401 / 访问拒绝**：请导出 `HF_TOKEN`。
- **响应质量不佳**：三值量化牺牲精度换取体积。若回答质量下降，可尝试其他仓库中更高比特位的量化。
- **推理速度慢**：通过 `n_gpu_layers: -1` 启用 GPU 卸载。
