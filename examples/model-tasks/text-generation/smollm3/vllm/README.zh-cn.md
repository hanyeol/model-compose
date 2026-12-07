# vLLM 文本生成（SmolLM3-3B）示例

本示例演示如何使用内置 **vLLM** 驱动运行 `text-generation` 任务：将 SmolLM3-3B 加载到专用虚拟环境中，并对原始提示进行续写。

## 概述

该工作流执行非流式、基于提示的文本生成：

1. **vLLM 引擎**：模型由 vLLM 在隔离的 `virtualenv` 运行时中加载，这样 vLLM 的依赖树与主 model-compose 环境保持分离。
2. **轻量基座模型**：`HuggingFaceTB/SmolLM3-3B`（磁盘约 6GB）是 3B 参数的 causal LM，此处不使用聊天模板，仅做纯粹的提示续写。
3. **基于 prompt 的形态**：接收单个 `prompt` 字符串，一次性返回续写结果。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 `PATH` 中可用。
- 强烈推荐支持 CUDA 的 GPU。vLLM 主要面向 Linux + NVIDIA，macOS/仅 CPU 环境无法运行此示例。
- 在 `max_model_len: 4096` 下，fp16 SmolLM3-3B 及其 KV 缓存至少需约 8GB 空闲显存。
- Python 3.10+（用于构建虚拟环境）。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/text-generation/smollm3/vllm
   ```

2. 首次运行时，组件会自动构建 `.venv/vllm`、安装 vLLM 并下载 SmolLM3 权重，无需手动配置。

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
     -d '{"input": {"prompt": "Once upon a time in a distant galaxy"}}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 输入提示
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"prompt": "Once upon a time in a distant galaxy"}'
   ```

## 组件详情

### 文本生成模型组件（vLLM）
- **类型**：`model` 组件，`task: text-generation`，`driver: vllm`
- **模型**：`HuggingFaceTB/SmolLM3-3B`（3B 参数，Apache-2.0 许可的 causal LM）
- **运行时**：位于 `.venv/vllm` 的 `virtualenv` —— vLLM 仅安装于此
- **引擎选项**：
  - `max_model_len: 4096` —— 为使示例在普通 GPU 上也能启动而设置的上下文窗口上限
  - `gpu_memory_utilization: 0.9` —— 引擎可占用的 GPU 显存比例

### 为何使用 vLLM
- **吞吐量**：PagedAttention 与持续批处理在并发请求堆积时能带来高于朴素 HuggingFace generate 的 tokens/sec。
- **确定性配置**：隔离的 virtualenv 使 vLLM 的庞大依赖树不污染主环境。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `prompt` | 文本 | 是 | 模型将要续写的初始文本 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | 文本 | 模型生成的续写结果 |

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

- **CUDA 错误 / 显存不足**：降低 `gpu_memory_utilization`（如 `0.7`）或 `max_model_len`，或改用更小的模型。
- **首次运行较慢**：vLLM 安装和模型下载发生在首次启动，后续运行会复用缓存。
- **vLLM 安装失败**：确认 CUDA 工具链版本在 vLLM 发行说明的支持范围内。

## 参考

- `../huggingface/` —— HuggingFace 驱动下的相同模型（不依赖 vLLM）
- `../sglang/` —— SGLang 驱动下的相同模型
