# Microsoft Phi-4 聊天补全示例

本示例演示如何在 HuggingFace 驱动上使用 **Microsoft Phi-4**(15B 参数、小而强的推理模型)运行 `chat-completion` 任务。

## 概览

该工作流执行非流式聊天补全:

1. **HuggingFace 驱动**: 默认驱动通过 `transformers` 加载模型,不会单独启动运行时。
2. **Phi-4**: `microsoft/phi-4` 是约 14-15B 的密集模型,基于经过精心筛选/合成的数据训练。它在数学、代码和推理任务上表现出色,同时仍可在单张 GPU 上实用地运行。
3. **标准聊天格式**: 接收 `system` 提示和 `user` 提示,并以一整块形式返回完整响应。

## 准备工作

### 先决条件

- 已安装 model-compose 且在 `PATH` 中可用。
- 全精度大约需要 28-32GB 显存的 CUDA GPU,bfloat16 下约 16GB。一般高端消费级 GPU 即可。
- 需约 28GB 的磁盘空间保存权重。

### 环境

1. 进入示例目录:
   ```bash
   cd examples/model-tasks/chat-completion/phi4/huggingface
   ```

2. 首次运行时,`transformers` 会将权重下载到 Hugging Face 缓存中。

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
         "user_prompt": "请证明前 n 个奇数之和等于 n 的平方。"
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
     "user_prompt": "请证明前 n 个奇数之和等于 n 的平方。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (HuggingFace)
- **Type**: `model` 组件,`task: chat-completion`
- **Model**: `microsoft/phi-4`
- **参数量**: 约 14-15B 密集参数
- **许可证**: 请查阅 Hugging Face Hub 上的 Microsoft Phi-4 模型卡
- **主要特性**: 单位参数下出色的数学/代码/推理能力、以精选与合成数据为主的训练、适合单 GPU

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

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### 采样参数

对于推理密集型任务,较低的温度通常更佳:

```yaml
action:
  params:
    temperature: 0.2
    top_p: 0.95
    do_sample: true
```

## 故障排查

- **CUDA 显存不足**: 切换到 bfloat16,或尝试社区提供的量化权重。
- **输出过于简短**: Phi-4 被训练为回答简洁。可通过显式的系统提示引导,例如 "请逐步思考并展示推理过程"。
- **首次运行较慢**: 首次启动时约下载 28GB 权重,后续运行将复用缓存。
