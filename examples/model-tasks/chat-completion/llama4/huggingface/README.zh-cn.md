# Llama 4 Scout 聊天补全示例

本示例演示如何在 HuggingFace 驱动上以 **Meta Llama 4 Scout**(活跃参数 17B 的混合专家聊天模型)运行 `chat-completion` 任务。

## 概览

该工作流执行非流式聊天补全:

1. **HuggingFace 驱动**: 默认驱动通过 `transformers` 加载模型,不会单独启动运行时。
2. **Llama 4 Scout 17B 16E**: `meta-llama/Llama-4-Scout-17B-16E-Instruct` 采用 16 个专家,每个 token 活跃约 17B 参数,在合理的活跃计算量下提供出色质量。
3. **标准聊天格式**: 接收 `system` 提示和 `user` 提示,并以一整块形式返回完整响应。

## 准备工作

### 先决条件

- 已安装 model-compose 且在 `PATH` 中可用。
- 需要显存较大的 CUDA GPU(全精度权重强烈推荐使用多 GPU)。
- 需要具备 Llama 4 许可接受记录的 Hugging Face 访问令牌。该模型为**受限(gated)模型**,请在启动服务前在环境中设置 `HF_TOKEN`(或 `HUGGING_FACE_HUB_TOKEN`)。

### 环境

1. 在 Hugging Face 模型页面(`meta-llama/Llama-4-Scout-17B-16E-Instruct`)接受 Llama 4 许可。

2. 导出令牌:
   ```bash
   export HF_TOKEN=hf_...
   ```

3. 进入示例目录:
   ```bash
   cd examples/model-tasks/chat-completion/llama4/huggingface
   ```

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
         "user_prompt": "请解释混合专家路由的工作原理。"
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
     "user_prompt": "请解释混合专家路由的工作原理。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (HuggingFace)
- **Type**: `model` 组件,`task: chat-completion`
- **Model**: `meta-llama/Llama-4-Scout-17B-16E-Instruct`
- **参数量**: 16 个专家,每个 token 活跃约 17B(总参数量远超此值)
- **许可证**: Meta Llama 4 Community License — **受限模型**,需在 Hugging Face 接受
- **主要特性**: 长上下文、指令调优、原生多语言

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

### 低精度加载

为适配更少的 GPU,可采用低精度加载:

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### 采样参数

```yaml
action:
  params:
    temperature: 0.7
    top_p: 0.95
    do_sample: true
```

## 故障排查

- **401 / 受限仓库错误**: 请确认已导出 `HF_TOKEN`,且该账户已接受 Llama 4 许可。
- **CUDA 显存不足**: 使用更低精度 dtype、将模型切分到更多 GPU,或在开发阶段改用较小的指令调优模型。
- **首次运行较慢**: 权重体积大,首启的时间主要花在下载上。
